package com.mechbuilder.vr.combat

import com.mechbuilder.vr.VrConfig
import com.mechbuilder.vr.add
import com.mechbuilder.vr.dist
import com.mechbuilder.vr.dot
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.MechStats
import com.mechbuilder.vr.mech.Slot
import com.mechbuilder.vr.mech.StatCalc
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.norm
import com.mechbuilder.vr.sub
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** The parts of a mech that can be shot off. */
enum class Zone(val label: String) {
  TORSO("Cockpit"), HEAD("Head"), ARM_L("Left arm"), ARM_R("Right arm"), LEGS("Legs"), BACK("Backpack"),
}

/** A sphere in world space that counts as part of a target for hit tests. */
class HitSphere(val zone: Zone, val c: Vector3, val r: Float)

class Hit(val target: Target, val zone: Zone, val point: Vector3, val dist: Float)

/** Where a target stands (its feet), for distances and steering. Falls back to its first hit sphere. */
fun Target.feet(): Vector3 = (this as? MechBody)?.pose?.t ?: spheres().firstOrNull()?.c ?: Vector3(0f, 0f, 0f)

/** Anything that can be shot. Local mechs apply damage themselves; proxies of remote mechs forward it over the network. */
interface Target {
  val id: Int
  val team: Int
  val alive: Boolean
  fun spheres(): List<HitSphere>
  fun damage(amount: Float, zone: Zone, fromId: Int, point: Vector3, ammo: AmmoType = AmmoType.STANDARD)
}

/**
 * The damage model of one mech.
 *
 * Armour is split between zones (cockpit 35 %, legs 20 %, arms 12 % each, head 10 %, backpack 11 %).
 * Hits to a zone also spill a quarter of their damage into the cockpit. A zone at 0 is destroyed:
 * arms stop their weapon, legs slow the mech to a crawl, the backpack stops its weapons and thrusters.
 * Cockpit at 0 destroys the mech. A shield absorbs damage first and recharges after a few quiet seconds.
 */
open class MechBody(override val id: Int, override val team: Int, bp: MechBlueprint) : Target {
  companion object {
    /** One point of part armour is this many hit points. Raise it for longer fights. */
    var ARMOR_TO_HP = 3.2f
    private val SHARE = mapOf(Zone.TORSO to 0.35f, Zone.LEGS to 0.20f, Zone.ARM_L to 0.12f, Zone.ARM_R to 0.12f, Zone.HEAD to 0.10f, Zone.BACK to 0.11f)
    private const val SHIELD_DELAY = 4f
  }

  var stats: MechStats = StatCalc.compute(bp)
    private set
  private var local = ArrayList<HitSphere>()
  private val hp = HashMap<Zone, Float>()
  private val hpMax = HashMap<Zone, Float>()
  var shield = 0f
    private set
  var shieldMax = 0f
    private set
  private var sinceHit = 99f

  var pose: Pose = Pose(Vector3(0f, 0f, 0f))
  override var alive = true
    protected set
  /**
   * True when this client decides how much health the mech has (your own mech, and bots on the host).
   * Copies of other pilots' mechs are not authoritative: shots still hit them for effects, but only their owner takes damage.
   */
  var authoritative = true

  var onDamaged: ((Float, Zone, Vector3, Int) -> Unit)? = null
  var onZoneLost: ((Zone) -> Unit)? = null
  var onDestroyed: ((Int) -> Unit)? = null

  val maxTotal get() = hpMax.values.sum()
  val total get() = hp.values.sum().coerceAtLeast(0f)
  /** 0..1 of the cockpit's health, which is what decides when the mech dies. */
  val coreFraction get() = ((hp[Zone.TORSO] ?: 0f) / max(1f, hpMax[Zone.TORSO] ?: 1f)).coerceIn(0f, 1f)
  fun fraction(z: Zone) = ((hp[z] ?: 0f) / max(1f, hpMax[z] ?: 1f)).coerceIn(0f, 1f)
  fun zoneAlive(z: Zone) = (hp[z] ?: 0f) > 0f

  /** Movement multiplier from leg damage. */
  val speedFactor get() = when {
    !zoneAlive(Zone.LEGS) -> 0.3f
    else -> 0.55f + 0.45f * fraction(Zone.LEGS)
  }

  init { reset(bp) }

  /** Rebuild from a (possibly new) blueprint at full health. */
  fun reset(bp: MechBlueprint) {
    stats = StatCalc.compute(bp)
    val total = max(150f, stats.armor) * ARMOR_TO_HP
    hp.clear(); hpMax.clear()
    for ((z, s) in SHARE) { hp[z] = total * s; hpMax[z] = total * s }
    shieldMax = stats.shield * 2f
    shield = shieldMax
    sinceHit = 99f
    burnLeft = 0f
    heatShock = 0f
    alive = true
    buildSpheres(bp)
    cachedFor = null
  }

  private fun buildSpheres(bp: MechBlueprint) {
    local = ArrayList()
    fun add(z: Zone, x: Float, y: Float, zz: Float, r: Float) { local += HitSphere(z, Vector3(x, y, zz * VrConfig.GLTF_Z_SIGN), r) }
    val legs = bp.part(Slot.LEGS)
    val torso = bp.part(Slot.TORSO)
    val ls = bp.scale(Slot.LEGS); val ts = bp.scale(Slot.TORSO)
    val hip = (legs?.socket("hip")?.pos?.y ?: 2.3f) * ls.y
    val th = (torso?.meta?.optDouble("height", 2.2)?.toFloat() ?: 2.2f) * ts.y
    val tracks = bp.parts[Slot.LEGS] == "legs_tracks"
    val wide = if (tracks) 1.2f else if (bp.parts[Slot.LEGS] == "legs_heavy") 0.85f else if (bp.parts[Slot.LEGS] == "legs_quad") 1.6f else 0.62f
    // legs: a column of spheres per leg, from the feet to the hip
    val steps = max(2, (hip / 0.7f).toInt())
    for (s in listOf(-1f, 1f)) for (i in 0 until steps) add(Zone.LEGS, s * wide, 0.5f + (hip - 0.8f) * i / max(1, steps - 1), 0f, if (tracks) 0.8f else 0.62f)
    // cockpit: a fat core made of three spheres
    add(Zone.TORSO, 0f, hip + th * 0.38f, 0f, 1.45f * ts.x)
    add(Zone.TORSO, 0f, hip + th * 0.70f, -0.1f, 1.25f * ts.x)
    add(Zone.TORSO, 0f, hip + th * 0.30f, 0.4f, 1.25f * ts.x)
    add(Zone.HEAD, 0f, hip + th + 0.3f, -0.2f, 0.55f)
    val shoulderX = 1.1f * ts.x + 0.9f
    for ((slot, side) in listOf(Slot.ARM_L to -1f, Slot.ARM_R to 1f)) {
      if (bp.parts[slot] == null) continue
      val zone = if (slot == Slot.ARM_L) Zone.ARM_L else Zone.ARM_R
      add(zone, side * shoulderX, hip + th * 0.55f, 0f, 0.75f)
      add(zone, side * shoulderX, hip + th * 0.30f, -0.35f, 0.7f)
      add(zone, side * shoulderX, hip + th * 0.05f, -0.8f, 0.7f)
    }
    add(Zone.BACK, 0f, hip + th * 0.50f, 1.2f * ts.z, 0.9f)
  }

  // world-space spheres are rebuilt only when the pose object changes (every hit test calls this)
  private var cachedFor: Pose? = null
  private var cached: List<HitSphere> = emptyList()
  override fun spheres(): List<HitSphere> {
    val p = pose
    if (p !== cachedFor) {
      cached = local.map { HitSphere(it.zone, p.t.add(p.q * it.c), it.r) }
      cachedFor = p
    }
    return cached
  }

  /** Repairs every zone by [fraction] of its maximum. Zones that were shot off come back working. */
  fun heal(fraction: Float) {
    if (!alive) return
    for (z in Zone.values()) {
      val m = hpMax[z] ?: continue
      hp[z] = min(m, max(0f, hp[z] ?: 0f) + m * fraction)
    }
  }

  /** Adds shield on top of the normal maximum. The extra slowly drains away. */
  fun boostShield(amount: Float) {
    if (!alive) return
    shield = min(max(shieldMax, 150f) * 1.6f, shield + amount)
  }

  /** World position of the middle of a zone, for smoke and sparks. */
  fun zoneCentre(z: Zone): Vector3 {
    val l = local.filter { it.zone == z }
    if (l.isEmpty()) return pose.t
    var x = 0f; var y = 0f; var zz = 0f
    for (s in l) { x += s.c.x; y += s.c.y; zz += s.c.z }
    val c = Vector3(x / l.size, y / l.size, zz / l.size)
    return pose.t.add(pose.q * c)
  }

  /** Centre of mass for aiming at. */
  val aimPoint: Vector3 get() = zoneCentre(Zone.TORSO)

  /** Seconds of spawn protection left: no damage at all. */
  var protectedFor = 0f
  /** Heat pushed onto this mech's weapons by EMP rounds; the brain collects it. */
  var heatShock = 0f
  private var burnLeft = 0f
  private var burnDps = 0f
  private var burnZone = Zone.TORSO
  private var burnFrom = 0
  val burning get() = burnLeft > 0f

  override fun damage(amount: Float, zone: Zone, fromId: Int, point: Vector3, ammo: AmmoType) {
    if (!alive || amount <= 0f || !authoritative || protectedFor > 0f) return
    sinceHit = 0f
    var a = amount * ammo.damage
    if (shield > 0f) {
      val vsS = a * ammo.vsShield
      val s = min(shield, vsS); shield -= s
      a = (vsS - s) / ammo.vsShield
    }
    a *= ammo.vsArmor
    if (ammo.burn > 0f) { burnLeft = 3f; burnDps = ammo.burn; burnZone = zone; burnFrom = fromId }
    if (ammo.heatOnHit > 0f) heatShock += ammo.heatOnHit
    applyHull(a, zone, fromId, point, amount)
  }

  private fun applyHull(a: Float, zone: Zone, fromId: Int, point: Vector3, reported: Float) {
    if (a > 0f) {
      val before = hp[zone] ?: 0f
      hp[zone] = before - a
      if (zone != Zone.TORSO) hp[Zone.TORSO] = (hp[Zone.TORSO] ?: 0f) - a * 0.25f
      if (before > 0f && (hp[zone] ?: 0f) <= 0f && zone != Zone.TORSO) onZoneLost?.invoke(zone)
    }
    if (reported > 0f) onDamaged?.invoke(reported, zone, point, fromId)
    if ((hp[Zone.TORSO] ?: 0f) <= 0f) {
      alive = false
      onDestroyed?.invoke(fromId)
    }
  }

  /** Call every frame: recharges the shield. */
  open fun update(dt: Float) {
    sinceHit += dt
    if (protectedFor > 0f) protectedFor = max(0f, protectedFor - dt)
    if (burnLeft > 0f && alive && authoritative) {
      burnLeft -= dt
      applyHull(burnDps * dt, burnZone, burnFrom, zoneCentre(burnZone), 0f)
    }
    if (alive && shield < shieldMax && sinceHit > SHIELD_DELAY) shield = min(shieldMax, shield + shieldMax * 0.18f * dt)
    if (shield > shieldMax) shield = max(shieldMax, shield - 6f * dt) // overshield from a pickup drains
  }

  /** True when this zone has been shot to pieces. */
  fun lost(z: Zone) = !zoneAlive(z)
}

/** All shootable things in the current match, plus the ray and blast tests projectiles use. */
object CombatWorld {
  private val targets = ArrayList<Target>()
  /** The local player's id, so hit markers only sound for your own shots. */
  var localId = 0

  fun add(t: Target) { if (t !in targets) targets += t }
  fun remove(t: Target) { targets.remove(t) }
  fun clear() = targets.clear()
  fun all(): List<Target> = targets
  fun find(id: Int): Target? = targets.firstOrNull { it.id == id }

  /** Nearest hit on the segment from [a] along [dir] for [maxDist], widened by [pad]. [skip] excludes the shooter and friends. */
  fun ray(a: Vector3, dir: Vector3, maxDist: Float, pad: Float = 0f, skip: (Target) -> Boolean): Hit? {
    val d = dir.norm()
    var best: Hit? = null
    for (t in targets) {
      if (!t.alive || skip(t)) continue
      for (s in t.spheres()) {
        val r = s.r + pad
        val oc = a.sub(s.c)
        val b = oc.dot(d)
        val c = oc.dot(oc) - r * r
        val disc = b * b - c
        if (disc < 0f) continue
        var tt = -b - sqrt(disc)
        if (tt < 0f) { if (c <= 0f) tt = 0f else continue } // started inside the sphere
        if (tt > maxDist) continue
        if (best == null || tt < best.dist) best = Hit(t, s.zone, a.add(d.mulf(tt)), tt)
      }
    }
    return best
  }

  fun segment(a: Vector3, b: Vector3, pad: Float, skip: (Target) -> Boolean): Hit? {
    val d = b.sub(a)
    val len = sqrt(d.dot(d))
    if (len < 1e-4f) return null
    return ray(a, d.mulf(1f / len), len, pad, skip)
  }

  /** Everything within [radius] of [c], with the zone nearest to the blast. */
  fun inRadius(c: Vector3, radius: Float, skip: (Target) -> Boolean): List<Hit> {
    val out = ArrayList<Hit>()
    for (t in targets) {
      if (!t.alive || skip(t)) continue
      var best: HitSphere? = null; var bd = Float.MAX_VALUE
      for (s in t.spheres()) {
        val d = max(0f, c.dist(s.c) - s.r)
        if (d < bd) { bd = d; best = s }
      }
      if (best != null && bd <= radius) out += Hit(t, best.zone, best.c, bd)
    }
    return out
  }

  /**
   * Delivers a hit: damages the target and plays effects. The shooter's own client does this for every shot it fires,
   * including shots at remote mechs, where [Target.damage] sends the damage over the network instead of changing health.
   */
  fun deliver(hit: Hit, amount: Float, fromId: Int, normal: Vector3? = null, ammo: AmmoType = AmmoType.STANDARD) {
    hit.target.damage(amount, hit.zone, fromId, hit.point, ammo)
    if (ammo == AmmoType.INCENDIARY) Vfx.fire(hit.point, 0.35f)
    if (ammo == AmmoType.EMP) Vfx.arc(hit.point, hit.point.add(Vector3(0f, 1.2f, 0f)))
    Vfx.impact(hit.point, normal, metal = true)
    Sfx.play("hit_metal", hit.point, 0.8f, reach = 50f)
    if (fromId == localId && hit.target.id != localId) Sfx.play("hitmarker", null, 0.7f)
  }

  fun blast(c: Vector3, radius: Float, damage: Float, fromId: Int, skip: (Target) -> Boolean, ammo: AmmoType = AmmoType.STANDARD) {
    for (h in inRadius(c, radius, skip)) {
      val f = 1f - (h.dist / radius).coerceIn(0f, 1f)
      deliver(Hit(h.target, h.zone, h.point, h.dist), damage * (0.35f + 0.65f * f), fromId, null, ammo)
    }
  }
}
