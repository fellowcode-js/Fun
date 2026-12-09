package com.mechbuilder.vr.mech

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.dist
import com.mechbuilder.vr.combat.Magazine
import com.mechbuilder.vr.combat.WeaponStats
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.norm
import com.mechbuilder.vr.script.MechScript
import com.mechbuilder.vr.script.ScriptHost
import com.mechbuilder.vr.script.ScriptNames
import com.mechbuilder.vr.script.ScriptRuntime
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import kotlin.math.max

/** What the logic editor shows. Compose state, written by [MechBrain]. */
object BrainState {
  var scriptError by mutableStateOf("")
  var warnings by mutableStateOf(listOf<String>())
  var runtimeErrors by mutableStateOf(listOf<String>())
  var log by mutableStateOf(listOf<String>())
  /** Live values of every variable the script has set, for the monitor. */
  var vars by mutableStateOf(listOf<Pair<String, String>>())
  var running by mutableStateOf(false)
  /** Variables the script assigns. Part actuators and output controls can be linked to these. */
  var assigned by mutableStateOf(listOf<String>())

  fun say(line: String) { log = (log + line).takeLast(10) }
}

/** The names the script checker should know about for a blueprint. */
object BrainNames {
  val SENSORS = listOf("hp", "heat", "heat_cap", "heat_pct", "power", "mass", "armor", "players", "shield", "legs_pct", "arml_pct", "armr_pct", "back_pct", "cockpit_pct", "alive",
      "ammo_l", "ammo_r", "ammo_sl", "ammo_sr", "ammo_back", "reloading", "locked", "burning", "dash_ready", "flares_ready")
  val CONSTANTS = mapOf("LEFT" to 0.0, "RIGHT" to 1.0, "SHOULDER_L" to 2.0, "SHOULDER_R" to 3.0, "BACK" to 4.0, "ALL" to -1.0)
  val FUNCTIONS = mapOf("fire" to 1..1, "reload" to 1..1, "dash" to 0..0, "flares" to 0..0)
  /** Physical controller inputs every script can read (0 or 1), on top of the cockpit controls. */
  val CONTROLLER = listOf("trig_l", "trig_r", "grip_l", "grip_r", "btn_a", "btn_b", "btn_x", "stick_l", "stick_r")

  fun of(bp: MechBlueprint) = ScriptNames(
      inputs = controlInputNames(bp.controls) + CONTROLLER,
      readOnly = SENSORS.toSet() + CONSTANTS.keys,
      functions = FUNCTIONS,
  )

  /** Compiles for the editor: updates [BrainState] immediately so typing shows errors live. */
  fun check(bp: MechBlueprint) {
    val c = MechScript.compile(bp.script, of(bp))
    BrainState.scriptError = c.error?.toString() ?: ""
    BrainState.warnings = c.warnings
    c.program?.let { BrainState.assigned = MechScript.assignedNames(it).toList().sorted() }
  }
}

/**
 * Runs a mech's script and everything it can touch: sensors, weapons with cooldown and heat, and
 * the linked part animations. One brain per mech the player owns.
 */
class MechBrain : ScriptHost {
  private var bp = MechBlueprint()
  private var stats: MechStats = StatCalc.compute(bp)
  private var rt: ScriptRuntime? = null
  private var asm: MechAssembler? = null
  private var pose = Pose(Vector3(0f, 0f, 0f))
  private val cooldown = HashMap<Slot, Float>()
  private var snapshotTimer = 0f

  /** The damage model of this mech. Set by [MechBaySystem]; null before the match. */
  var body: MechBody? = null
  /** Who this mech's shots belong to. */
  var shooter = Shooter(0, 1)
  /** World point the pilot is aiming at (their gaze, converged on whatever it hits). Null = straight ahead. */
  var aimPoint: Vector3? = null
  /** Called for every weapon fired, so the network layer can tell other players. */
  var onShot: ((spec: com.mechbuilder.vr.combat.ShotSpec, origin: Vector3, dir: Vector3, homing: Int?) -> Unit)? = null
  /** What missiles home in on: the enemy the pilot has held their gaze on (see MechBaySystem). */
  var lockTarget: com.mechbuilder.vr.combat.Target? = null
  /** Seconds of free firing left from a coolant pickup. */
  var coolantTime = 0f
    private set

  /** Coolant pickup: dumps all heat and stops heat building for a while. */
  fun cool(seconds: Float = 8f) { heat = 0f; coolantTime = seconds; overheatWarned = false }
  private var overheatWarned = false
  private val mags = HashMap<Slot, Magazine>()
  private val weapon = HashMap<Slot, WeaponStats>()
  private val chargeT = HashMap<Slot, Float>()   // seconds held, for charge weapons
  private val chargeIdle = HashMap<Slot, Float>()  // seconds since the trigger was last held
  /** Movement abilities live in the bay system; it installs these. They return false when not ready. */
  var onDash: (() -> Boolean)? = null
  var onFlares: (() -> Boolean)? = null
  var dashReady = true
  var flaresReady = true

  /** Rounds left and magazine size for the HUD, per weapon slot. */
  fun ammoOf(slot: Slot): Pair<Int, Int>? = mags[slot]?.let { it.left to it.size }
  fun reloadingOf(slot: Slot): Float = mags[slot]?.reloading ?: 0f
  fun chargeOf(slot: Slot): Float = weapon[slot]?.let { w -> if (w.charge > 0f) ((chargeT[slot] ?: 0f) / w.charge).coerceIn(0f, 1f) else 0f } ?: 0f

  val hp: Float get() = body?.let { it.total / MechBody.ARMOR_TO_HP } ?: stats.armor
  var heat = 0f
    private set
  var players = 1
  val heatFraction: Float get() = if (stats.heatCapacity > 0f) (heat / stats.heatCapacity).coerceIn(0f, 1f) else 0f

  /** Bumped on every restart so the cockpit knows to re-send its control values. */
  var generation = 0
    private set

  override val functions get() = BrainNames.FUNCTIONS

  override fun read(name: String): Any? = when (name) {
    "hp" -> hp.toDouble()
    "shield" -> (body?.shield ?: 0f).toDouble()
    "legs_pct" -> pct(Zone.LEGS)
    "arml_pct" -> pct(Zone.ARM_L)
    "armr_pct" -> pct(Zone.ARM_R)
    "back_pct" -> pct(Zone.BACK)
    "cockpit_pct" -> pct(Zone.TORSO)
    "alive" -> if (body?.alive != false) 1.0 else 0.0
    "ammo_l" -> (mags[Slot.WEAPON_L]?.left ?: 0).toDouble()
    "ammo_r" -> (mags[Slot.WEAPON_R]?.left ?: 0).toDouble()
    "ammo_sl" -> (mags[Slot.SHOULDER_L]?.left ?: 0).toDouble()
    "ammo_sr" -> (mags[Slot.SHOULDER_R]?.left ?: 0).toDouble()
    "ammo_back" -> (mags[Slot.BACK]?.left ?: 0).toDouble()
    "reloading" -> if (mags.values.any { it.busy }) 1.0 else 0.0
    "locked" -> if (lockTarget?.alive == true) 1.0 else 0.0
    "burning" -> if (body?.burning == true) 1.0 else 0.0
    "dash_ready" -> if (dashReady) 1.0 else 0.0
    "flares_ready" -> if (flaresReady) 1.0 else 0.0
    "heat" -> heat.toDouble()
    "heat_cap" -> stats.heatCapacity.toDouble()
    "heat_pct" -> if (stats.heatCapacity > 0f) (heat / stats.heatCapacity * 100f).toDouble() else 0.0
    "power" -> stats.powerBalance.toDouble()
    "mass" -> stats.mass.toDouble()
    "armor" -> stats.armor.toDouble()
    "players" -> players.toDouble()
    else -> BrainNames.CONSTANTS[name]
  }

  private fun pct(z: Zone): Double = ((body?.fraction(z) ?: 1f) * 100f).toDouble()

  private fun slotsOf(t: Int): List<Slot> = when (t) {
    -1 -> SHOOTERS
    0 -> listOf(Slot.WEAPON_L); 1 -> listOf(Slot.WEAPON_R); 2 -> listOf(Slot.SHOULDER_L); 3 -> listOf(Slot.SHOULDER_R); 4 -> listOf(Slot.BACK)
    else -> emptyList()
  }

  override fun call(name: String, args: List<Any>): Any? {
    when (name) {
      "fire" -> slotsOf((args[0] as? Double)?.toInt() ?: return null).forEach { fireSlot(it) }
      "reload" -> slotsOf((args[0] as? Double)?.toInt() ?: return null).forEach { mags[it]?.startReload() }
      "dash" -> return if (onDash?.invoke() == true) 1.0 else 0.0
      "flares" -> return if (onFlares?.invoke() == true) 1.0 else 0.0
    }
    return null
  }

  override fun log(text: String) = BrainState.say(text)

  /** (Re)compile the blueprint's script and start it. Call when the script, controls or parts change. */
  fun restart(newBp: MechBlueprint) {
    bp = newBp
    stats = StatCalc.compute(bp)
    heat = 0f
    overheatWarned = false
    mags.clear(); weapon.clear(); chargeT.clear(); chargeIdle.clear()
    scriptUsesController = BrainNames.CONTROLLER.any { Regex("\\b$it\\b").containsMatchIn(bp.script) }
    for (slot in SHOOTERS) {
      val p = bp.part(slot) ?: continue
      if (p.stat("damage") <= 0f || p.stat("rate") <= 0f) continue
      val w = WeaponStats.of(p)
      weapon[slot] = w
      mags[slot] = Magazine(w.magazine, w.reload).also { m ->
        m.onReload = { start -> Sfx.play(if (start) "switch" else "button", pose.t, 0.8f, pitch = if (start) 0.8f else 1.3f) }
      }
    }
    cooldown.clear()
    BrainState.log = emptyList()
    val c = MechScript.compile(bp.script, BrainNames.of(bp))
    BrainState.scriptError = c.error?.toString() ?: ""
    BrainState.warnings = c.warnings
    rt = c.program?.let { ScriptRuntime(it, this).also { r -> r.start() } }
    BrainState.running = rt != null
    BrainState.runtimeErrors = emptyList()
    generation++
  }

  fun stop() {
    rt = null
    BrainState.running = false
  }

  /** The cockpit calls this when a control's value changes. */
  fun setInput(name: String, value: Double) {
    rt?.setInput(name, value)
  }

  /** Current value of any variable, for lamps and gauges. */
  fun value(name: String): Float {
    // script variables first, then sensors (heat, hp, ammo_l ...), so gauges and lamps can show either
    val r = rt
    if (r != null && r.vars.containsKey(name)) return r.num(name).toFloat()
    return ((read(name) as? Double) ?: 0.0).toFloat()
  }

  fun update(dt: Float, assembler: MechAssembler, mechPose: Pose) {
    lastDt = dt
    asm = assembler
    pose = mechPose
    val r = rt
    if (r != null) {
      r.tick(dt.toDouble())
      assembler.animate({ n -> r.num(n).toFloat() }, dt)
    }
    for (k in cooldown.keys.toList()) cooldown[k] = max(0f, (cooldown[k] ?: 0f) - dt)
    val venting = (r?.num("vent") ?: 0.0) >= 0.5
    heat = max(0f, heat - stats.heatCapacity * (if (venting) 0.30f else 0.07f) * dt)
    body?.update(dt)
    body?.let { if (it.heatShock > 0f) { heat += it.heatShock; it.heatShock = 0f } }
    mags.values.forEach { it.update(dt) }
    // charge weapons fire when the trigger is let go (no fire() call for a moment)
    for ((slot, w) in weapon) {
      if (w.charge <= 0f) continue
      val held = chargeT[slot] ?: 0f
      if (held <= 0f) continue
      val idle = (chargeIdle[slot] ?: 0f) + dt
      chargeIdle[slot] = idle
      if (idle > 0.12f) {
        chargeT[slot] = 0f
        if (held >= w.charge * 0.2f) releaseShot(slot, (held / w.charge).coerceIn(0.2f, 1f))
      }
    }
    if (coolantTime > 0f) { coolantTime = max(0f, coolantTime - dt); heat = 0f }

    snapshotTimer += dt
    if (snapshotTimer > 0.25f && r != null) {
      snapshotTimer = 0f
      val ctl = controlInputNames(bp.controls)
      BrainState.vars = r.vars.entries
          .filter { it.key !in ctl }
          .sortedBy { it.key }
          .take(24)
          .map { (k, v) -> k to (if (v is Double) (if (v == Math.floor(v)) v.toLong().toString() else String.format(java.util.Locale.ROOT, "%.2f", v)) else v.toString()) }
      BrainState.runtimeErrors = r.errors.toList()
    }
  }

  /** Which damage zone has to be intact for a weapon slot to work. */
  private fun zoneOf(slot: Slot) = when (slot) {
    Slot.WEAPON_L, Slot.SHOULDER_L -> Zone.ARM_L
    Slot.WEAPON_R, Slot.SHOULDER_R -> Zone.ARM_R
    else -> Zone.BACK
  }

  /** True when the script reads any controller input itself; then the built-in trigger/grip bindings stay off. */
  var scriptUsesController = false
    private set

  /** Pulls the trigger on a group of weapons (0 left, 1 right, 2/3 shoulders, 4 back, -1 all). Used by the default bindings. */
  fun trigger(t: Int) = slotsOf(t).forEach { fireSlot(it) }
  fun reloadAll() = mags.values.forEach { it.startReload() }
  fun addHeat(h: Float) { heat += h }

  /** Refills every magazine (respawn, pickups). */
  fun refillAmmo() = mags.values.forEach { it.refill() }

  private fun fireSlot(slot: Slot) {
    val part = bp.part(slot) ?: return
    val w = weapon[slot] ?: return
    val b = body
    if (b != null && (!b.alive || b.lost(zoneOf(slot)))) return
    if (w.charge > 0f) {
      // holding the trigger charges; the shot leaves on release (see update)
      val m = mags[slot]
      if (m != null && (m.busy || m.empty)) { m.startReload(); return }
      if ((cooldown[slot] ?: 0f) > 0f) return
      val before = chargeT[slot] ?: 0f
      chargeT[slot] = (before + lastDt).coerceAtMost(w.charge)
      chargeIdle[slot] = 0f
      if (before <= 0f) Sfx.play("power_up", pose.t, 0.6f, pitch = 0.7f)
      asm?.muzzles?.get(slot)?.firstOrNull()?.let { mz -> if (Math.random() < 0.3) com.mechbuilder.vr.fx.Vfx.glint(pose.t.add(pose.q * mz.pos), com.mechbuilder.vr.fx.Vfx.CYAN) }
      return
    }
    if ((cooldown[slot] ?: 0f) > 0f) return
    if (!checkHeat(slot)) return
    val m = mags[slot]
    if (m != null && !m.take()) {
      cooldown[slot] = 0.2f
      if (!m.busy) Sfx.play("dryfire", pose.t, 0.5f)
      return
    }
    cooldown[slot] = 1f / w.rate
    heat += max(0f, w.heat)
    shoot(slot, part, w, 1f)
  }

  private fun checkHeat(slot: Slot): Boolean {
    val cap = stats.heatCapacity
    if (cap > 0f && heat >= cap && coolantTime <= 0f) {
      if (!overheatWarned) { overheatWarned = true; BrainState.say("overheated"); Sfx.play("overheat", pose.t, 0.8f) }
      cooldown[slot] = 0.25f
      Sfx.play("dryfire", pose.t, 0.5f)
      return false
    }
    overheatWarned = false
    return true
  }

  private fun releaseShot(slot: Slot, frac: Float) {
    val part = bp.part(slot) ?: return
    val w = weapon[slot] ?: return
    if (!checkHeat(slot)) return
    if (mags[slot]?.take() == false) return
    cooldown[slot] = 1f / w.rate
    heat += max(0f, w.heat) * (0.4f + 0.6f * frac)
    shoot(slot, part, w, frac)
  }

  private fun shoot(slot: Slot, part: PartDef, w: WeaponStats, frac: Float) {
    val muzzles = asm?.muzzles?.get(slot) ?: return
    val spec = w.spec(bp.scale(slot).average, frac)
    val aim = aimPoint
    val fwd = pose.q * Vector3.Forward
    val smart = part.meta.optBoolean("smart", false) || part.forge == null
    for (m in muzzles) {
      val origin = pose.t.add(pose.q * m.pos)
      var dir = fwd
      if (aim != null) {
        val d = aim.sub(origin).norm()
        if (d.dot(fwd) > 0f) dir = d // never fire backwards through your own mech
      }
      val homes = w.kind == "missile" || w.kind == "swarm"
      val lock = if (homes && smart) lockTarget?.takeIf { it.alive } else null
      val shot = if (aim != null) spec.copy(aimDist = aim.dist(origin)) else spec
      Combat.shots.fire(shot, origin, dir, shooter, lock)
      onShot?.invoke(shot, origin, dir, lock?.id)
    }
    if (muzzles.isNotEmpty()) com.mechbuilder.vr.Haptics.recoil(slot, part.stat("damage"))
  }

  private var lastDt = 0f

  companion object {
    val SHOOTERS = listOf(Slot.WEAPON_L, Slot.WEAPON_R, Slot.SHOULDER_L, Slot.SHOULDER_R, Slot.BACK)
  }
}
