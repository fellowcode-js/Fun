package com.mechbuilder.vr.combat

import com.mechbuilder.vr.dist
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.game.PoseCodec
import com.mechbuilder.vr.mech.Combat
import com.mechbuilder.vr.mech.Ground
import com.mechbuilder.vr.mech.MechAssembler
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.PaintScheme
import com.mechbuilder.vr.mech.Shooter
import com.mechbuilder.vr.mech.Slot
import com.mechbuilder.vr.mech.StatCalc
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.norm
import com.mechbuilder.vr.yawFacing
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.SceneObjectSystem
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

const val BOT_TEAM = -1000

/**
 * Who is on whose side. Co-op (Survival): every pilot on one team against the bots. Team Battle: [assign] maps pilots
 * and bots to Red/Blue. Otherwise every pilot is on their own and the bots share a team.
 */
object Teams {
  @Volatile var coop = false
  @Volatile var assign: Map<Int, Int> = emptyMap()
}
fun teamOfPlayer(id: Int) = Teams.assign[id] ?: if (Teams.coop) 1 else id + 1
fun teamOfBot(id: Int) = Teams.assign[id] ?: BOT_TEAM

/** A ready-made opponent: a real blueprint built from the shipped parts. */
class BotPreset(val name: String, val bp: MechBlueprint, val skill: Float)

object BotPresets {
  private fun bp(
      name: String, torso: String, legs: String, arm: String, head: String, wl: String, wr: String,
      shL: String?, shR: String?, back: String?, paint: PaintScheme,
  ) = MechBlueprint(
      name = name,
      parts = buildMap {
        put(Slot.TORSO, torso); put(Slot.LEGS, legs); put(Slot.ARM_L, arm); put(Slot.ARM_R, arm); put(Slot.HEAD, head)
        put(Slot.WEAPON_L, wl); put(Slot.WEAPON_R, wr)
        shL?.let { put(Slot.SHOULDER_L, it) }; shR?.let { put(Slot.SHOULDER_R, it) }; back?.let { put(Slot.BACK, it) }
      },
      paint = paint,
      controls = emptyList(),
      script = "",
  )

  private fun paint(p: Long, s: Long, a: Long) = PaintScheme(p.toInt(), s.toInt(), a.toInt())

  val ALL: List<BotPreset> = listOf(
      BotPreset("Gnat", bp("Gnat", "torso_scout", "legs_strider", "arm_light", "head_cyclops", "wpn_gatling", "wpn_laser", "sh_shield", "sh_plate", "back_wings", paint(0xFF8E1F1F, 0xFF22262C, 0xFFFFD23A)), 0.7f),
      BotPreset("Raider", bp("Raider", "torso_raider", "legs_biped", "arm_std", "head_visor", "wpn_autocannon", "wpn_missile", "sh_plate", "sh_plate", "back_thrust", paint(0xFF3F4F2E, 0xFF2A2D30, 0xFFE0A030)), 0.65f),
      BotPreset("Bruiser", bp("Bruiser", "torso_hauler", "legs_heavy", "arm_heavy", "head_dome", "wpn_piledriver", "wpn_flamer", "sh_cannon", "sh_disc", "back_cargo", paint(0xFF5A3A22, 0xFF2B2B2E, 0xFFFF6A1A)), 0.7f),
      BotPreset("Sniper", bp("Sniper", "torso_frame", "legs_quad", "arm_std", "head_radar", "wpn_railgun", "wpn_plasma", "sh_plate", "sh_plate", "back_artillery", paint(0xFF2E4A66, 0xFF20252B, 0xFF47D9FF)), 0.75f),
      BotPreset("Warlord", bp("Warlord", "torso_fortress", "legs_tracks", "arm_piston", "head_twin", "wpn_gatling", "wpn_grenade", "sh_cannon", "sh_rack", "back_rockets", paint(0xFF4A2A5C, 0xFF1E1F24, 0xFFFF3A6A)), 0.7f),
  )

  fun get(i: Int) = ALL[((i % ALL.size) + ALL.size) % ALL.size]
}

/** How hard bots play. Chosen on the terminal. */
enum class BotSkill(val label: String, val aim: Float, val damage: Float, val turn: Float, val react: Float) {
  EASY("Easy", 0.55f, 0.5f, 0.7f, 1.6f),
  NORMAL("Normal", 0.8f, 0.75f, 1.0f, 1.0f),
  HARD("Hard", 1.05f, 1.0f, 1.3f, 0.6f),
}

/**
 * One AI mech. Only the host (or a solo player) runs these; everybody else sees a picture driven by snapshots.
 *
 * Each frame it picks the nearest enemy, turns toward it and keeps the range its weapons like, strafing to dodge.
 * It only fires with a clear line of sight; when cover blocks the view it pushes in to flank. Badly damaged, it
 * runs for a repair crate if one is up. Missiles home on its target.
 */
class Bot(
    id: Int,
    val presetIndex: Int,
    sceneObjects: () -> SceneObjectSystem,
    private val skill: BotSkill,
    /** Extra skill from survival waves, 0..1. */
    private val bonus: Float = 0f,
) : MechBody(id, teamOfBot(id), BotPresets.get(presetIndex).bp) {
  val preset = BotPresets.get(presetIndex)
  private val bp = preset.bp
  val asm = MechAssembler(sceneObjects)
  private val rng = java.util.Random()
  private val shooter = Shooter(id, teamOfBot(id))
  private var x = 0f
  private var z = 0f
  var yaw = 0f // degrees, 0 = +Z
    private set
  private var phase = 0f
  private var strafe = 1f
  private var strafeTimer = 2f
  private var targetTimer = 0f
  private var target: Target? = null
  private var aimErr = Vector3(0f, 0f, 0f)
  private var aimTimer = 0f
  private var smokeTimer = 0f
  private var blindTime = 0f
  private var stuckTime = 0f
  private var retreatT = 0f
  private val cooldown = HashMap<Slot, Float>()
  private var speedBase = 5f
  /** Seconds until the bot comes back; <0 while alive. */
  var respawnIn = -1f
  /** False in survival: a dead bot stays dead. */
  var canRespawn = true
  /** Seconds since death, so the host keeps telling clients about it for a moment. */
  var deadFor = 0f
    private set

  var onShot: ((Int, ShotSpec, Vector3, Vector3, Int?) -> Unit)? = null
  var onKilled: ((Bot, Int) -> Unit)? = null
  /** Where to respawn: the manager picks the pad farthest from enemies. */
  var spawnPicker: (() -> Pair<Vector3, Float>)? = null
  /** King of the Hill: where to go when nothing is worth shooting nearby. */
  var objective: (() -> Vector3?)? = null
  /** Nearest repair crate that is up, or null. */
  var findRepair: ((Vector3) -> Vector3?)? = null

  private val aimSkill get() = (preset.skill * skill.aim + bonus * 0.3f).coerceIn(0.2f, 1.2f)

  init {
    onZoneLost = { z ->
      Vfx.explosion(zoneCentre(z), 0.7f)
      Sfx.play("part_break", zoneCentre(z), 1f, reach = 90f)
    }
    onDestroyed = { by -> die(by) }
  }

  fun spawnAt(p: Vector3, headingDeg: Float) {
    x = p.x; z = p.z; yaw = headingDeg
    respawn(false)
  }

  private fun respawn(pick: Boolean) {
    reset(bp)
    if (pick) spawnPicker?.invoke()?.let { (p, h) -> x = p.x; z = p.z; yaw = h }
    speedBase = stats.topSpeed / 6f * (0.9f + 0.1f * skill.turn)
    respawnIn = -1f
    deadFor = 0f
    cooldown.clear()
    mags.clear()
    target = null
    protectedFor = 3f
    val pose = poseNow()
    this.pose = pose
    asm.build(bp, pose)
    CombatWorld.add(this)
    Vfx.dust(pose.t, 1.2f)
    Sfx.play("respawn", pose.t, 0.8f, reach = 80f)
  }

  private fun poseNow(bob: Float = 0f): Pose {
    val rad = Math.toRadians(yaw.toDouble())
    return Pose(Vector3(x, Ground.y(x, z) + bob, z), yawFacing(sin(rad).toFloat(), cos(rad).toFloat()))
  }

  private fun die(by: Int) {
    val c = zoneCentre(Zone.TORSO)
    Vfx.explosion(c, 3f)
    Sfx.play("mech_death", c, 1f, reach = 160f)
    asm.destroy()
    CombatWorld.remove(this)
    respawnIn = if (canRespawn) 9f * skill.react.coerceAtLeast(0.8f) else -1f
    deadFor = 0f
    onKilled?.invoke(this, by)
  }

  val gone get() = !alive && respawnIn < 0f

  private fun weaponSlots() = listOf(Slot.WEAPON_L, Slot.WEAPON_R, Slot.SHOULDER_L, Slot.SHOULDER_R, Slot.BACK)
  private fun zoneOf(s: Slot) = when (s) { Slot.WEAPON_L, Slot.SHOULDER_L -> Zone.ARM_L; Slot.WEAPON_R, Slot.SHOULDER_R -> Zone.ARM_R; else -> Zone.BACK }

  /** How far this bot likes to stay from its target, from what it can still shoot. */
  private fun preferredRange(): Float {
    var weight = 0f
    var sum = 0f
    var close = 0f
    for (s in weaponSlots()) {
      val p = bp.part(s) ?: continue
      if (p.stat("damage") <= 0f || lost(zoneOf(s))) continue
      val r = p.stat("range", 50f)
      val w = p.stat("damage") * p.stat("rate", 1f) * p.stat("pellets", 1f).coerceAtLeast(1f)
      weight += w; sum += w * min(r, 120f)
      if (r <= 8f) close += w
    }
    if (weight <= 0f) return 0f
    // a build that does a third or more of its damage with melee weapons fights up close
    if (close >= weight * 0.3f) return 4.5f
    return (sum / weight * 0.4f).coerceIn(10f, 55f)
  }

  private fun pickTarget() {
    var best: Target? = null; var bd = Float.MAX_VALUE
    val eye = eye()
    for (t in CombatWorld.all()) {
      if (!t.alive || t.team == team) continue
      val c = (t as? MechBody)?.aimPoint ?: t.feet()
      var d = t.feet().dist(pose.t)
      if (!Obstacles.lineOfSight(eye, c)) d *= 1.6f // prefer targets it can see
      if (t === target) d *= 0.8f // and stick with the current one
      if (d < bd) { bd = d; best = t }
    }
    target = best
  }

  private fun eye() = pose.t.add(Vector3(0f, asmHeight() * 0.8f, 0f))
  private fun asmHeight() = if (asm.height > 1f) asm.height else 5f

  /** Runs one frame of AI. */
  fun think(dt: Float) {
    if (!alive) {
      deadFor += dt
      if (respawnIn >= 0f) {
        respawnIn -= dt
        if (respawnIn < 0f) respawn(true)
      }
      return
    }
    update(dt)
    for (k in cooldown.keys.toList()) cooldown[k] = max(0f, (cooldown[k] ?: 0f) - dt)
    mags.values.forEach { it.update(dt) }
    // harder bots shake off missiles with flares
    flareCd -= dt
    if (flareCd <= 0f && skill != BotSkill.EASY && Combat.shots.isTargeted(id) && rng.nextFloat() < 0.5f * skill.turn) {
      flareCd = 14f
      Combat.shots.flares(id, pose.t.add(Vector3(0f, asmHeight() * 0.7f, 0f)), pose.q * Vector3.Forward)
    }

    targetTimer -= dt
    if (targetTimer <= 0f || target?.alive != true) { targetTimer = 1f * skill.react; pickTarget() }
    val t = target
    val sf = speedFactor
    var moving = 0f
    val eye = eye()

    // badly hurt: head for a repair crate
    val repair = if (coreFraction < 0.4f) findRepair?.invoke(pose.t) else null
    // the hill wins over a far-away target
    val obj = objective?.invoke()
    val tFar = t == null || t.feet().dist(pose.t) > 45f
    val hill = if (repair == null && obj != null && tFar && kotlin.math.hypot(obj.x - x, obj.z - z) > 5f) obj else null

    if (t != null || repair != null || hill != null) {
      val aimAt = t?.let { (it as? MechBody)?.aimPoint ?: it.spheres().firstOrNull()?.c }
      val sees = aimAt != null && Obstacles.lineOfSight(eye, aimAt)
      blindTime = if (sees) 0f else blindTime + dt
      val goal = repair ?: hill ?: aimAt!!
      val to = goal.sub(pose.t)
      val dist = sqrt(to.x * to.x + to.z * to.z)
      // face the target when it can shoot it, otherwise face where it is going
      val faceAt = if (aimAt != null && (sees || repair == null)) aimAt.sub(pose.t) else to
      val wantYaw = Math.toDegrees(Math.atan2(faceAt.x.toDouble(), faceAt.z.toDouble())).toFloat()
      val err = wrap(wantYaw - yaw)
      yaw += kotlin.math.sign(err) * min(abs(err), 85f * skill.turn * sf * dt)
      val rad = Math.toRadians(yaw.toDouble())
      val fx = sin(rad).toFloat(); val fz = cos(rad).toFloat()
      val rx = fz; val rz = -fx
      // movement in world space toward/away from the goal plus a strafe
      val gx = if (dist > 0.01f) to.x / dist else 0f
      val gz = if (dist > 0.01f) to.z / dist else 0f
      strafeTimer -= dt
      if (strafeTimer <= 0f) { strafeTimer = 1.2f + rng.nextFloat() * 2.6f; strafe = if (rng.nextBoolean()) 1f else -1f }
      var vf = 0f; var vs = 0f
      if (repair != null || hill != null) {
        vf = 1f
      } else {
        val pref = preferredRange()
        when {
          blindTime > 1.2f -> { vf = 0.8f; vs = strafe * 0.6f } // no line of sight: push in and around the cover
          pref <= 6f -> vf = if (dist > pref) 1f else 0f // melee: close in
          dist > pref + 6f -> vf = 1f
          // back off when too close, but never kite for ever: after a few seconds stand and strafe instead,
          // otherwise a faster bot runs a slower one across the whole map and nobody gets hurt
          dist < pref - 6f && retreatT < 3.5f -> { vf = -0.7f; retreatT += dt }
          else -> vs = strafe * 0.75f
        }
        if (vf >= 0f) retreatT = max(0f, retreatT - dt * 0.6f)
      }
      // a long way from the fight on the big map: run in Overdrive like players do
      val spd = speedBase * 0.8f * sf * (if (dist > 90f && blindTime > 0.5f) 1.5f else 1f)
      // forward is toward the goal (not the facing), strafe is across the facing
      var nx = x + (gx * vf + rx * vs) * spd * dt
      var nz = z + (gz * vf + rz * vs) * spd * dt
      val r = sqrt(nx * nx + nz * nz)
      if (r > Arena.radius - 12f) { nx = x - x / r * spd * dt; nz = z - z / r * spd * dt } // turn back from the map edge
      // keep out of other mechs and out of cover
      for (o in CombatWorld.all()) {
        if (o === this || !o.alive) continue
        val c = o.feet()
        val dx = nx - c.x; val dz = nz - c.z
        val dd = sqrt(dx * dx + dz * dz)
        if (dd < 3.2f && dd > 0.01f) { nx += dx / dd * (3.2f - dd) * 0.5f; nz += dz / dd * (3.2f - dd) * 0.5f }
      }
      val (px, pz) = Obstacles.push(nx, nz, 2.0f)
      val wanted = sqrt((nx - x) * (nx - x) + (nz - z) * (nz - z))
      nx = px; nz = pz
      val got = sqrt((nx - x) * (nx - x) + (nz - z) * (nz - z))
      // sliding along a wall and getting nowhere: flip the strafe to go round the other way
      if (wanted > 0.01f && got < wanted * 0.3f) { stuckTime += dt; if (stuckTime > 0.6f) { strafe = -strafe; stuckTime = 0f; blindTime = 2f } } else stuckTime = 0f
      moving = got / max(dt, 1e-4f)
      x = nx; z = nz

      aimTimer -= dt
      if (aimTimer <= 0f) {
        aimTimer = 0.6f
        val e = (1.15f - aimSkill) * 2.2f + 0.15f
        aimErr = Vector3((rng.nextFloat() - 0.5f) * e, (rng.nextFloat() - 0.5f) * e, (rng.nextFloat() - 0.5f) * e)
      }
      if (t != null && aimAt != null && sees) {
        val facing = aimAt.sub(pose.t)
        val ferr = abs(wrap(Math.toDegrees(Math.atan2(facing.x.toDouble(), facing.z.toDouble())).toFloat() - yaw))
        if (ferr < 16f) fire(t, aimAt.add(aimErr), aimAt.dist(pose.t))
      }
    }
    phase += moving * dt * 0.55f
    val bob = if (moving > 0.5f) sin(phase * 6.2832f) * 0.05f else 0f
    if (moving > 0.5f && (phase % 1f) < (moving * dt * 0.55f)) Sfx.play("footstep", pose.t, 0.7f, reach = 70f)
    pose = poseNow(bob)
    asm.setPose(pose)

    // damaged parts smoke and burn
    smokeTimer -= dt
    if (smokeTimer <= 0f) {
      smokeTimer = 0.18f
      for (zn in Zone.values()) {
        val f = fraction(zn)
        if (f < 0.35f) {
          val c = zoneCentre(zn)
          Vfx.smoke(c, 0.3f + (0.35f - f), 1.4f)
          if (f <= 0f) Vfx.fire(c, 0.35f)
        }
      }
    }
  }

  private val mags = HashMap<Slot, Magazine>()
  private var flareCd = 0f

  private fun fire(t: Target, aim: Vector3, dist: Float) {
    for (slot in weaponSlots()) {
      val part = bp.part(slot) ?: continue
      val muzzles = asm.muzzles[slot] ?: continue
      if (lost(zoneOf(slot)) || (cooldown[slot] ?: 0f) > 0f) continue
      if (part.stat("rate") <= 0f) continue
      val w = WeaponStats.of(part)
      if (dist > w.range * 0.92f) continue
      val mag = mags.getOrPut(slot) { Magazine(w.magazine, w.reload) }
      if (!mag.take()) continue
      cooldown[slot] = (1f / w.rate) * (1f + 0.25f * (skill.react - 1f)).coerceAtLeast(0.7f) + rng.nextFloat() * 0.15f + (if (w.charge > 0f) w.charge * 0.8f else 0f)
      val scale = skill.damage * (0.75f + preset.skill * 0.35f) * (1f + bonus * 0.4f)
      val spec = w.spec(scale, 0.85f)
      for (m in muzzles) {
        val origin = pose.t.add(pose.q * m.pos)
        val dir = aim.sub(origin).norm()
        val homing = if (w.kind == "missile" || w.kind == "swarm") t else null
        val shot = spec.copy(aimDist = aim.dist(origin))
        Combat.shots.fire(shot, origin, dir, shooter, homing)
        onShot?.invoke(id, shot, origin, dir, homing?.id)
      }
    }
  }

  private fun wrap(a: Float): Float { var v = a % 360f; if (v > 180f) v -= 360f; if (v < -180f) v += 360f; return v }

  fun snapshot(): JSONObject =
      JSONObject().put("i", id).put("k", presetIndex).put("p", PoseCodec.toJson(pose)).put("a", if (alive) 1 else 0)

  fun destroyAll() {
    asm.destroy()
    CombatWorld.remove(this)
  }
}

/** Spawns and runs the bots of a match. Host only. */
class BotManager(private val sceneObjects: () -> SceneObjectSystem) {
  val bots = ArrayList<Bot>()
  private class Wreck(val pos: Vector3, var t: Float)
  private val wrecks = ArrayList<Wreck>()
  private var nextId = 1
  var onShot: ((Int, ShotSpec, Vector3, Vector3, Int?) -> Unit)? = null
  var onKilled: ((Bot, Int) -> Unit)? = null
  var findRepair: ((Vector3) -> Vector3?)? = null
  /** All spawn pads; respawns use [Arena.choosePad] (near the fight, never on top of it). [padsFor] narrows them per team (Team Battle). */
  var pads: List<Pair<Vector3, Float>> = emptyList()
  var padsFor: ((Int) -> List<Pair<Vector3, Float>>)? = null
  /** A place every bot should fight over (King of the Hill), or null. */
  var objective: (() -> Vector3)? = null

  private fun farthestPad(team: Int): Pair<Vector3, Float> {
    val enemies = CombatWorld.all().filter { it.alive && it.team != team }.map { it.feet() }
    val friends = CombatWorld.all().filter { it.alive && it.team == team && team != BOT_TEAM }.map { it.feet() }
    val list = padsFor?.invoke(team)?.ifEmpty { null } ?: pads
    if (list.isEmpty()) return Vector3(0f, 0f, 0f) to 0f
    return list[Arena.choosePad(list.map { it.first }, enemies, friends)]
  }

  /** Adds one bot. Ids count down from -1 and are never reused in a match, so clients cannot mix them up. */
  fun add(preset: Int, at: Pair<Vector3, Float>, skill: BotSkill, respawns: Boolean, bonus: Float = 0f): Bot {
    val b = Bot(-(nextId++), preset, sceneObjects, skill, bonus)
    b.canRespawn = respawns
    b.onShot = { id, spec, o, d, h -> onShot?.invoke(id, spec, o, d, h) }
    b.onKilled = { bot, by ->
      wrecks += Wreck(bot.zoneCentre(Zone.TORSO), 7f)
      onKilled?.invoke(bot, by)
    }
    b.spawnPicker = { farthestPad(b.team) }
    b.objective = { objective?.invoke() }
    b.findRepair = { p -> findRepair?.invoke(p) }
    b.spawnAt(at.first, at.second)
    bots += b
    return b
  }

  fun spawn(count: Int, spots: List<Pair<Vector3, Float>>, skill: BotSkill) {
    clear()
    for (i in 0 until count) add(i, spots[i % spots.size], skill, true)
  }

  val aliveCount get() = bots.count { it.alive }

  fun update(dt: Float) {
    bots.forEach { it.think(dt) }
    // a dead bot that will not come back is dropped once clients have had time to see it die
    bots.removeAll { b -> (b.gone && b.deadFor > 3f).also { if (it) b.destroyAll() } }
    val iter = wrecks.iterator()
    while (iter.hasNext()) {
      val w = iter.next()
      w.t -= dt
      if (w.t <= 0f) { iter.remove(); continue }
      Vfx.fire(w.pos, 0.6f)
      Vfx.smoke(w.pos.add(Vector3(0f, 0.5f, 0f)), 0.6f, 2f)
    }
  }

  fun snapshots(): JSONArray = JSONArray().also { a -> bots.forEach { a.put(it.snapshot()) } }
  fun byId(id: Int) = bots.firstOrNull { it.id == id }

  fun clear() {
    bots.forEach { it.destroyAll() }
    bots.clear()
    wrecks.clear()
    nextId = 1
  }
}
