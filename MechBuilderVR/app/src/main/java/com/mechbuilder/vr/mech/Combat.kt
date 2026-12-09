package com.mechbuilder.vr.mech

import androidx.core.net.toUri
import com.mechbuilder.vr.combat.AmmoType
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.Hit
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Obstacles
import com.mechbuilder.vr.combat.ShotSpec
import com.mechbuilder.vr.combat.Target
import com.mechbuilder.vr.combat.feet
import com.mechbuilder.vr.dist
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.lookAlong
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.norm
import com.meta.spatial.core.Color4
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Sphere
import com.meta.spatial.toolkit.Transform
import kotlin.math.min
import kotlin.math.sqrt

/** Height of the ground at a point. The desert map installs a real sampler; elsewhere the floor is flat at 0. */
object Ground {
  @Volatile var sampler: ((Float, Float) -> Float)? = null
  fun y(x: Float, z: Float): Float = sampler?.invoke(x, z) ?: 0f
}

/** Who fired, for damage and friendly-fire rules. */
class Shooter(val id: Int, val team: Int) {
  fun skip(t: Target) = t.id == id || t.team == team
}

/** Shared by every mech in the scene. Updated once per frame by GameSystem. */
object Combat {
  val shots = Projectiles()
}

/**
 * Weapon fire. Bullets, missiles, plasma, grenades, flak, swarm rockets and mines are real projectiles tested against
 * every target and every piece of cover each frame (swept, so fast shots cannot skip through). Rail, laser, lance, arc,
 * flame and melee are instant rays. Explosives damage everything in their blast radius. Ammo types change damage,
 * add burn, EMP heat or a small blast, and tint the tracer.
 */
class Projectiles {
  private class Shot(
      val e: Entity, var pos: Vector3, var vel: Vector3, var life: Float, val gravity: Float,
      val size: Vector3, val rot: Quaternion, val spec: ShotSpec, val who: Shooter, val damage: Float,
      var homing: Target?, val turnRate: Float,
  ) {
    var age = 0f
    var decoy: Vector3? = null
    var stuck = false // mines that have landed
    val kind get() = spec.kind
  }

  private class Flare(val e: Entity, var pos: Vector3, var vel: Vector3, var life: Float)

  private val shots = ArrayList<Shot>()
  private val flares = ArrayList<Flare>()
  private val rng = java.util.Random()

  private fun ball(pos: Vector3, size: Vector3, rot: Quaternion, color: Color4): Entity =
      Entity.create(
          listOf(
              Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
              Sphere(1f),
              Scale(size),
              Material().apply { baseColor = color; unlit = true },
              Transform(Pose(pos, rot)),
          ),
      )

  private fun spawn(
      pos: Vector3, vel: Vector3, life: Float, size: Vector3, color: Color4, spec: ShotSpec, who: Shooter, damage: Float,
      gravity: Float = 0f, stretch: Boolean = true, homing: Target? = null, turnRate: Float = 0f,
  ) {
    if (shots.size > 160) { val old = shots.removeAt(0); old.e.destroy() }
    val rot = if (stretch && (vel.x != 0f || vel.y != 0f || vel.z != 0f)) lookAlong(vel) else Quaternion(0f, 0f, 0f)
    shots += Shot(ball(pos, size, rot, spec.ammo.tint ?: color), pos, vel, life, gravity, size, rot, spec, who, damage, homing, turnRate)
    // a missile locked onto you: warn the pilot
    if (homing != null && homing.id == CombatWorld.localId && who.id != CombatWorld.localId) Sfx.play("warn", null, 0.8f, pitch = 1.3f)
  }

  /** Clips an instant shot so it stops on cover. */
  private fun clip(origin: Vector3, d: Vector3, len: Float) = Obstacles.rayDist(origin, d, len)

  /** Blast radius in metres for explosive kinds (ammo can add a small one to anything). */
  private fun blastRadius(spec: ShotSpec) = when (spec.kind) {
    "missile" -> 5f; "mortar" -> 8f; "grenade" -> 5.5f; "plasma" -> 3.5f; "swarm" -> 2.6f; "flak" -> 6f; "mine" -> 6.5f
    else -> spec.ammo.splash
  }

  private fun jitter(d: Vector3, spread: Float): Vector3 =
      if (spread <= 0f) d else d.add(Vector3((rng.nextFloat() - 0.5f) * 2 * spread, (rng.nextFloat() - 0.5f) * 2 * spread, (rng.nextFloat() - 0.5f) * 2 * spread)).norm()

  /** Older call sites: a stock weapon kind with standard rounds. */
  fun fire(kind: String, origin: Vector3, dir: Vector3, range: Float, who: Shooter, damage: Float, aimAssist: Float = 0.25f, homing: Target? = null) =
      fire(ShotSpec(kind, damage, range), origin, dir, who, homing, aimAssist)

  /** Fires one barrel. [homing] is used by missiles and swarm rockets. */
  fun fire(spec: ShotSpec, origin: Vector3, dir: Vector3, who: Shooter, homing: Target? = null, aimAssist: Float = 0.25f) {
    val d = dir.norm()
    val kind = spec.kind
    val damage = spec.damage
    val range = spec.range
    val ammo = spec.ammo
    val yellow = Color4(1f, 0.85f, 0.35f, 1f)
    val cyan = Color4(0.2f, 0.9f, 1f, 1f)
    val orange = Color4(1f, 0.5f, 0.1f, 1f)
    Vfx.muzzle(origin, d, kind)
    Sfx.play(Sfx.fireSound(kind), origin, 1f, pitch = if (kind == "lance") 0.8f + 0.4f * spec.charge else 1f, reach = 90f)
    fun instant(len0: Float, pad: Float, color: Color4, width: Float, life: Float, dmg: Float) {
      val len = clip(origin, d, len0)
      val hit = CombatWorld.ray(origin, d, len, pad, who::skip)
      val end = hit?.point ?: origin.add(d.mulf(len))
      Vfx.beam(origin, end, ammo.tint ?: color, width, life)
      if (hit != null) CombatWorld.deliver(hit, dmg, who.id, d.mulf(-1f), ammo)
      else if (len < len0) { Vfx.impact(end, null, false); Vfx.sparks(end, 6, 7f) }
      if (ammo.splash > 0f) explode(spec, end, who, dmg * 0.5f)
    }
    when (kind) {
      "rail" -> instant(min(range, 450f), aimAssist, cyan, 0.12f, 0.22f, damage)
      "lance" -> {
        // charged beam: width, damage and look grow with the charge
        val c = spec.charge.coerceIn(0.2f, 1f)
        instant(min(range, 300f), aimAssist + 0.2f * c, Color4(0.75f, 0.5f, 1f, 1f), 0.08f + 0.22f * c, 0.15f + 0.25f * c, damage * c)
        if (c > 0.9f) Vfx.shock(origin.add(d.mulf(0.6f)), 2.6f, energy = true)
      }
      "beam" -> instant(min(range, 220f), aimAssist, Color4(1f, 0.35f, 0.25f, 1f), 0.05f, 0.08f, damage)
      "arc" -> {
        val len = clip(origin, d, min(range, 40f))
        val hit = CombatWorld.ray(origin, d, len, 1.2f, who::skip)
        val end = hit?.point ?: origin.add(d.mulf(len * 0.6f))
        Vfx.arc(origin, end)
        if (hit != null) CombatWorld.deliver(hit, damage, who.id, d.mulf(-1f), ammo)
      }
      "melee" -> {
        val hit = CombatWorld.ray(origin, d, clip(origin, d, 7f), 1.4f, who::skip)
        if (hit != null) {
          CombatWorld.deliver(hit, damage, who.id, d.mulf(-1f), ammo)
          Vfx.sparks(hit.point, 18, 11f)
          Sfx.play("hit_metal", hit.point, 1f)
        }
      }
      "flame" -> {
        val len = clip(origin, d, min(range, 35f))
        repeat(3) { val k = min(len, 1.5f + it * 5f); Vfx.fire(origin.add(d.mulf(k)), 0.5f + it * 0.3f) }
        val hit = CombatWorld.ray(origin, d, len, 1.1f, who::skip)
        if (hit != null) CombatWorld.deliver(hit, damage, who.id, d.mulf(-1f), if (ammo == AmmoType.STANDARD) AmmoType.INCENDIARY else ammo)
      }
      "missile" -> spawn(origin, d.mulf(60f * spec.speed), range / 60f, Vector3(0.09f, 0.09f, 0.4f), orange, spec, who, damage, homing = homing, turnRate = if (homing != null) 70f else 0f)
      "swarm" -> repeat(spec.pellets.coerceAtLeast(1)) {
        val v = jitter(d, 0.35f).add(Vector3(0f, 0.25f, 0f)).norm().mulf(42f * spec.speed)
        spawn(origin, v, range / 40f, Vector3(0.06f, 0.06f, 0.26f), orange, spec, who, damage, homing = homing, turnRate = if (homing != null) 140f else 30f)
      }
      "flak" -> spawn(origin, d.mulf(95f * spec.speed), range / 95f, Vector3(0.12f, 0.12f, 0.3f), yellow, spec, who, damage)
      "mine" -> spawn(origin, d.mulf(22f).add(Vector3(0f, 5f, 0f)), 45f, Vector3(0.22f, 0.12f, 0.22f), Color4(1f, 0.25f, 0.15f, 1f), spec, who, damage, gravity = 14f, stretch = false)
      "plasma" -> spawn(origin, d.mulf(55f * spec.speed), range / 55f, Vector3(0.26f, 0.26f, 0.26f), cyan, spec, who, damage, stretch = false)
      "grenade" -> spawn(origin, d.mulf(38f * spec.speed).add(Vector3(0f, 6f, 0f)), 4f, Vector3(0.14f, 0.14f, 0.14f), Color4(0.7f, 1f, 0.3f, 1f), spec, who, damage, gravity = 14f, stretch = false)
      "mortar" -> {
        // a lobbed shell: fixed 4.2 s flight, so the horizontal speed picks where it lands (at the aim point when known)
        val hl = kotlin.math.hypot(d.x, d.z)
        val hx = if (hl > 1e-3f) d.x / hl else 0f; val hz = if (hl > 1e-3f) d.z / hl else 1f
        val reach = if (spec.aimDist > 0f) spec.aimDist.coerceIn(14f, minOf(range, 140f)) else 90f
        spawn(origin, Vector3(hx * reach / 4.2f, 42f, hz * reach / 4.2f), 8f, Vector3(0.2f, 0.2f, 0.2f), orange, spec, who, damage, gravity = 20f, stretch = false)
      }
      "scatter" -> repeat(maxOf(9, spec.pellets)) {
        spawn(origin, jitter(d, maxOf(0.11f, spec.spread)).mulf(120f * spec.speed), min(range, 55f) / 120f, Vector3(0.05f, 0.05f, 0.3f), yellow, spec, who, damage)
      }
      else -> repeat(spec.pellets.coerceAtLeast(1)) { // gun, forged guns and anything new
        val sp = 150f * spec.speed
        spawn(origin, jitter(d, spec.spread).mulf(sp), range / sp, Vector3(0.06f, 0.06f, 0.5f), yellow, spec, who, damage)
      }
    }
  }

  private fun explode(spec: ShotSpec, p: Vector3, who: Shooter, damage: Float) {
    val r = blastRadius(spec)
    if (r <= 0f) return
    val big = spec.kind == "mortar" || spec.kind == "mine"
    Vfx.explosion(p, when { big -> 1.6f; spec.kind == "plasma" || spec.kind == "swarm" -> 0.7f; r < 3f -> 0.45f; else -> 1f })
    Sfx.play(if (r < 4f) "explosion_small" else "explosion", p, 1f, reach = 110f)
    CombatWorld.blast(p, r, damage, who.id, who::skip, spec.ammo)
  }

  /** Live bullets, missiles and flares; the QA bot watches it for leaks. */
  val active get() = shots.size + flares.size

  /** True while a homing shot is chasing [id]. */
  fun isTargeted(id: Int) = shots.any { it.homing?.id == id && it.decoy == null && it.turnRate > 0f }

  /** Throws decoy flares from [pos]. Missiles chasing [ownerId] will mostly go for the flares instead. */
  fun flares(ownerId: Int, pos: Vector3, facing: Vector3) {
    if (flares.size > 48) return // a flood of flare messages cannot flood the scene
    repeat(6) {
      val v = Vector3((rng.nextFloat() - 0.5f) * 10f - facing.x * 4f, 6f + rng.nextFloat() * 5f, (rng.nextFloat() - 0.5f) * 10f - facing.z * 4f)
      flares += Flare(ball(pos, Vector3(0.18f, 0.18f, 0.18f), Quaternion(0f, 0f, 0f), Color4(1f, 0.85f, 0.5f, 1f)), pos, v, 3.2f)
    }
    Sfx.play("power_up", pos, 0.8f, pitch = 1.8f, reach = 60f)
    for (s in shots) {
      if (s.homing?.id == ownerId && rng.nextFloat() < 0.75f) s.decoy = flares.lastOrNull()?.pos
    }
  }

  fun update(dt: Float) {
    updateFlares(dt)
    var i = 0
    while (i < shots.size) {
      val s = shots[i]
      s.age += dt
      s.life -= dt
      if (s.stuck) { if (!updateMine(s, dt)) { shots.removeAt(i); continue }; i++; continue }
      val prev = s.pos
      steer(s, dt)
      s.vel = Vector3(s.vel.x, s.vel.y - s.gravity * dt, s.vel.z)
      s.pos = s.pos.add(s.vel.mulf(dt))
      when (s.kind) {
        "missile", "swarm" -> Vfx.trail(s.pos, s.vel)
        "plasma" -> if (rng.nextFloat() < 0.5f) Vfx.trail(s.pos, s.vel, energy = true)
        "mortar", "grenade" -> if (rng.nextFloat() < 0.4f) Vfx.smoke(s.pos, 0.15f, 0.6f)
      }
      // flak: proximity fuse
      if (s.kind == "flak" && s.age > 0.12f) {
        val near = CombatWorld.inRadius(s.pos, 5f, s.who::skip)
        if (near.isNotEmpty()) { explode(s.spec, s.pos, s.who, s.damage); s.e.destroy(); shots.removeAt(i); continue }
      }

      val hit: Hit? = CombatWorld.segment(prev, s.pos, min(0.3f, 0.12f + s.size.x), s.who::skip)
      val wall = Obstacles.segmentHit(prev, s.pos)
      val d2 = { v: Vector3 -> val q = v.sub(prev); q.x * q.x + q.y * q.y + q.z * q.z }
      val wallFirst = wall != null && (hit == null || d2(wall) < d2(hit.point))
      if (wall != null && wallFirst) s.pos = wall
      val ground = Ground.y(s.pos.x, s.pos.z)
      val hitGround = s.pos.y < ground || wallFirst
      val expired = s.life <= 0f
      val mechHit = if (wallFirst) null else hit

      if (s.kind == "mine" && hitGround && mechHit == null) {
        // land and arm instead of exploding
        s.stuck = true; s.life = 40f; s.age = 0f
        s.pos = Vector3(s.pos.x, (if (wallFirst) s.pos.y else ground) + 0.06f, s.pos.z)
        s.e.setComponent(Transform(Pose(s.pos)))
        Sfx.play("switch", s.pos, 0.6f, reach = 25f)
        i++; continue
      }
      if (mechHit != null || hitGround || (expired && blastRadius(s.spec) > 0f)) {
        val at = mechHit?.point ?: if (wallFirst) s.pos else Vector3(s.pos.x, if (s.pos.y < ground) ground else s.pos.y, s.pos.z)
        if (s.kind in EXPLOSIVE) {
          explode(s.spec, at, s.who, s.damage)
        } else {
          if (mechHit != null) CombatWorld.deliver(mechHit, s.damage, s.who.id, null, s.spec.ammo)
          else if (wallFirst) {
            Vfx.sparks(at, 6, 6f)
            Vfx.smoke(at, 0.2f, 0.6f, dark = false)
            if (rng.nextFloat() < 0.4f) Sfx.play("hit_ground", at, 0.6f, reach = 40f)
          } else {
            Vfx.impact(at, null, false)
            if (rng.nextFloat() < 0.4f) Sfx.play("hit_ground", at, 0.6f, reach = 40f)
          }
          if (s.spec.ammo.splash > 0f) explode(s.spec, at, s.who, s.damage * 0.5f)
        }
        s.e.destroy()
        shots.removeAt(i)
        continue
      }
      if (expired) { s.e.destroy(); shots.removeAt(i); continue }
      s.e.setComponent(Transform(Pose(s.pos, if (s.vel.x != 0f || s.vel.z != 0f) lookAlong(s.vel) else s.rot)))
      i++
    }
  }

  private fun steer(s: Shot, dt: Float) {
    if (s.turnRate <= 0f || s.age < 0.15f) return
    val aim: Vector3 = s.decoy ?: run {
      val t = s.homing ?: return
      if (!t.alive) return
      (t as? MechBody)?.aimPoint ?: t.feet()
    }
    val speed = sqrt(s.vel.x * s.vel.x + s.vel.y * s.vel.y + s.vel.z * s.vel.z)
    val cur = s.vel.norm()
    val want = aim.sub(s.pos).norm()
    val k = (Math.toRadians(s.turnRate.toDouble()).toFloat() * dt).coerceAtMost(1f)
    s.vel = cur.add(want.sub(cur).mulf(k)).norm().mulf(speed)
  }

  /** A landed mine: blinks, arms after a second, goes off when an enemy mech walks close. Returns false once gone. */
  private fun updateMine(s: Shot, dt: Float): Boolean {
    val blink = ((s.age * 2f).toInt() % 2) == 0
    s.e.setComponent(Scale(if (blink || s.age < 1f) s.size else Vector3(s.size.x * 0.6f, s.size.y * 0.6f, s.size.z * 0.6f)))
    if (s.life <= 0f) { s.e.destroy(); return false }
    if (s.age > 1f && CombatWorld.inRadius(s.pos, 3.6f, s.who::skip).isNotEmpty()) {
      Sfx.play("warn", s.pos, 1f, pitch = 1.6f, reach = 30f)
      explode(s.spec, s.pos.add(Vector3(0f, 0.6f, 0f)), s.who, s.damage)
      s.e.destroy()
      return false
    }
    return true
  }

  private fun updateFlares(dt: Float) {
    val it = flares.iterator()
    while (it.hasNext()) {
      val f = it.next()
      f.life -= dt
      if (f.life <= 0f) { f.e.destroy(); it.remove(); continue }
      f.vel = Vector3(f.vel.x * 0.98f, f.vel.y - 6f * dt, f.vel.z * 0.98f)
      f.pos = f.pos.add(f.vel.mulf(dt))
      f.e.setComponent(Transform(Pose(f.pos)))
      if (java.util.Random().nextFloat() < 0.5f) Vfx.smoke(f.pos, 0.15f, 0.8f, dark = false)
    }
    // missiles chasing a flare keep chasing its latest position
    for (s in shots) {
      val d = s.decoy ?: continue
      val nearest = flares.minByOrNull { it.pos.dist(d) }
      s.decoy = nearest?.pos
    }
  }

  fun clear() {
    shots.forEach { it.e.destroy() }
    shots.clear()
    flares.forEach { it.e.destroy() }
    flares.clear()
  }

  companion object {
    val EXPLOSIVE = setOf("missile", "mortar", "grenade", "plasma", "swarm", "flak", "mine")
  }
}
