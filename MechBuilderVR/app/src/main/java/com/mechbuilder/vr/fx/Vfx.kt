package com.mechbuilder.vr.fx

import androidx.core.net.toUri
import com.mechbuilder.vr.add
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

/**
 * Particle effects built from pooled unlit spheres: muzzle flashes, fireballs, smoke, sparks, dust,
 * shock rings, beams. Particles shrink instead of fading (the material has no alpha), and change colour in
 * stages (white -> yellow -> orange -> grey) to read like fire.
 */
object Vfx {
  /** Particle budget. Lower this if the frame rate drops in big fights. */
  var MAX = 240

  private class P(val e: Entity) {
    var pos = Vector3(0f, 0f, 0f)
    var vel = Vector3(0f, 0f, 0f)
    var rot = Quaternion(0f, 0f, 0f)
    var drag = 0f
    var gravity = 0f
    var age = 0f
    var life = 1f
    var s0 = Vector3(0.1f, 0.1f, 0.1f)
    var s1 = Vector3(0f, 0f, 0f)
    var stages: List<Pair<Float, Color4>> = emptyList() // (age fraction at which the colour starts, colour)
    var stage = -1
    var peak = 0.25f // fraction of life at which the particle is largest
  }

  private val live = ArrayList<P>()
  private val free = ArrayList<P>()
  private val rng = java.util.Random()
  private fun rf() = rng.nextFloat()
  private fun rs() = rng.nextFloat() * 2f - 1f

  val WHITE = Color4(1f, 1f, 0.9f, 1f)
  val YELLOW = Color4(1f, 0.85f, 0.3f, 1f)
  val ORANGE = Color4(1f, 0.45f, 0.08f, 1f)
  val RED = Color4(0.75f, 0.14f, 0.04f, 1f)
  val SMOKE1 = Color4(0.22f, 0.21f, 0.2f, 1f)
  val SMOKE2 = Color4(0.38f, 0.36f, 0.33f, 1f)
  val CYAN = Color4(0.25f, 0.9f, 1f, 1f)
  val CYAN_W = Color4(0.8f, 1f, 1f, 1f)
  val DUST = Color4(0.78f, 0.66f, 0.46f, 1f)
  val SPARK = Color4(1f, 0.8f, 0.35f, 1f)
  val GREEN = Color4(0.55f, 1f, 0.25f, 1f)

  private val FIRE = listOf(0f to WHITE, 0.12f to YELLOW, 0.35f to ORANGE, 0.65f to RED, 0.85f to SMOKE1)
  private val SMOKE = listOf(0f to SMOKE1, 0.5f to SMOKE2)

  private fun make(): P {
    val e = Entity.create(
        listOf(
            Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
            Sphere(1f),
            Scale(Vector3(0f, 0f, 0f)),
            Material().apply { baseColor = WHITE; unlit = true },
            Transform(Pose(Vector3(0f, -500f, 0f))),
        ),
    )
    return P(e)
  }

  private fun spawn(
      pos: Vector3, vel: Vector3, life: Float, s0: Float, s1: Float, stages: List<Pair<Float, Color4>>,
      drag: Float = 0f, gravity: Float = 0f, peak: Float = 0.25f, stretch: Boolean = false, long: Float = 1f,
  ): P? {
    if (live.size >= MAX) {
      // drop the oldest particle rather than refuse the new one
      val old = live.removeAt(0); hide(old); free += old
    }
    val p = if (free.isNotEmpty()) free.removeAt(free.size - 1) else make()
    p.pos = pos; p.vel = vel; p.life = life; p.age = 0f; p.drag = drag; p.gravity = gravity; p.peak = peak
    p.s0 = if (stretch) Vector3(s0, s0, s0 * long) else Vector3(s0, s0, s0)
    p.s1 = if (stretch) Vector3(s1, s1, s1 * long) else Vector3(s1, s1, s1)
    p.rot = if (stretch) lookAlong(vel) else Quaternion(0f, 0f, 0f)
    p.stages = stages
    p.stage = -1
    live += p
    apply(p)
    return p
  }

  private fun hide(p: P) {
    p.e.setComponent(Scale(Vector3(0f, 0f, 0f)))
    p.e.setComponent(Transform(Pose(Vector3(0f, -500f, 0f))))
  }

  private fun apply(p: P) {
    val f = (p.age / p.life).coerceIn(0f, 1f)
    // size runs from s0 to s1 over the life, eased in for the first part and shrunk away over the last 40 %
    val ease = if (f < p.peak) 0.35f + 0.65f * (f / p.peak) else 1f
    val fall = if (f > 0.6f) 1f - (f - 0.6f) / 0.4f else 1f
    val k = ease * fall
    p.e.setComponent(Scale(Vector3((p.s0.x + (p.s1.x - p.s0.x) * f) * k, (p.s0.y + (p.s1.y - p.s0.y) * f) * k, (p.s0.z + (p.s1.z - p.s0.z) * f) * k)))
    p.e.setComponent(Transform(Pose(p.pos, p.rot)))
    var st = p.stage
    while (st + 1 < p.stages.size && f >= p.stages[st + 1].first) st++
    if (st != p.stage && st >= 0) {
      p.stage = st
      val c = p.stages[st].second
      p.e.setComponent(Material().apply { baseColor = c; unlit = true })
    }
  }

  fun update(dt: Float) {
    var i = 0
    while (i < live.size) {
      val p = live[i]
      p.age += dt
      if (p.age >= p.life) {
        hide(p); free += p; live.removeAt(i); continue
      }
      val damp = 1f / (1f + p.drag * dt)
      p.vel = Vector3(p.vel.x * damp, p.vel.y * damp - p.gravity * dt, p.vel.z * damp)
      p.pos = p.pos.add(p.vel.mulf(dt))
      apply(p)
      i++
    }
  }

  fun clear() {
    live.forEach { hide(it); free += it }
    live.clear()
  }

  // ---- effects --------------------------------------------------------------------------------------------

  private fun scatterDir(d: Vector3, spread: Float): Vector3 =
      d.add(Vector3(rs() * spread, rs() * spread, rs() * spread)).norm()

  /** Flash and puff at a muzzle. [kind] is the weapon's "fire" meta. */
  fun muzzle(pos: Vector3, dir: Vector3, kind: String) {
    val d = dir.norm()
    val energy = kind == "plasma" || kind == "beam" || kind == "arc" || kind == "rail" || kind == "lance"
    val stg = if (energy) listOf(0f to CYAN_W, 0.3f to CYAN) else listOf(0f to WHITE, 0.25f to YELLOW, 0.6f to ORANGE)
    val big = when (kind) { "rail", "mortar", "scatter", "grenade", "plasma", "lance", "flak" -> 1.6f; "missile" -> 1.2f; "gatling" -> 0.6f; else -> 1f }
    spawn(pos.add(d.mulf(0.15f)), d.mulf(3f), 0.09f, 0.34f * big, 0.1f, stg, peak = 0.3f)
    spawn(pos.add(d.mulf(0.35f)), d.mulf(6f), 0.07f, 0.14f * big, 0.04f, stg, stretch = true, long = 4f, peak = 0.3f)
    if (!energy && kind != "flame") repeat(2) { spawn(pos.add(d.mulf(0.3f)), scatterDir(d, 0.35f).mulf(2f + rf() * 3f), 0.5f, 0.1f * big, 0.32f * big, SMOKE, drag = 2.5f, peak = 0.6f) }
    if (kind == "rail" || kind == "mortar") shock(pos.add(d.mulf(0.4f)), 2.2f * big, energy)
  }

  /** Expanding ring-ish shock: a fast flat-ish sphere that grows and vanishes. */
  fun shock(pos: Vector3, radius: Float, energy: Boolean = false) {
    spawn(pos, Vector3(0f, 0f, 0f), 0.22f, radius * 0.25f, radius, listOf(0f to if (energy) CYAN else DUST), peak = 0.05f)
  }

  /** The big one: fireball, rolling smoke, sparks, debris, shock and a ground puff. [power] 1 = missile, 3 = mech death. */
  fun explosion(pos: Vector3, power: Float = 1f) {
    val n = (6 * power).toInt().coerceIn(4, 22)
    spawn(pos, Vector3(0f, 0f, 0f), 0.16f, 1.4f * power, 0.5f * power, listOf(0f to WHITE, 0.4f to YELLOW), peak = 0.15f)   // flash
    repeat(n) {
      val d = Vector3(rs(), rf() * 0.9f + 0.1f, rs()).norm()
      spawn(pos.add(d.mulf(0.2f * power)), d.mulf((2f + rf() * 4f) * power), 0.55f + rf() * 0.5f * power, (0.5f + rf() * 0.5f) * power, 0.1f, FIRE, drag = 2.2f, peak = 0.3f)
    }
    repeat((n * 0.7f).toInt().coerceAtLeast(3)) {
      val d = Vector3(rs() * 0.7f, 0.5f + rf(), rs() * 0.7f).norm()
      spawn(pos.add(Vector3(0f, 0.3f * power, 0f)), d.mulf((1.5f + rf() * 2.5f) * power), 1.6f + rf() * 1.6f * power, (0.4f + rf() * 0.4f) * power, (1.0f + rf() * 0.8f) * power, SMOKE, drag = 1.2f, gravity = -0.8f, peak = 0.5f)
    }
    sparks(pos, (10 * power).toInt().coerceIn(8, 36), 9f * power)
    if (power >= 1.5f) debris(pos, (power * 4).toInt())
    shock(pos, 3.5f * power)
    dust(Vector3(pos.x, pos.y, pos.z), power)
  }

  /** Hot streaks that fall with gravity. */
  fun sparks(pos: Vector3, count: Int, speed: Float = 8f, normal: Vector3? = null) {
    val base = normal?.norm() ?: Vector3(0f, 1f, 0f)
    repeat(count) {
      val d = if (normal != null) base.add(Vector3(rs() * 0.8f, rs() * 0.8f, rs() * 0.8f)).norm() else Vector3(rs(), rf() * 0.8f + 0.2f, rs()).norm()
      val v = d.mulf(speed * (0.4f + rf() * 0.9f))
      spawn(pos, v, 0.35f + rf() * 0.45f, 0.05f, 0.015f, listOf(0f to WHITE, 0.3f to SPARK, 0.7f to ORANGE), drag = 0.4f, gravity = 14f, stretch = true, long = 4f, peak = 0.1f)
    }
  }

  /** Chunks of armour flying out and falling. */
  fun debris(pos: Vector3, count: Int) {
    repeat(count) {
      val d = Vector3(rs(), rf() * 1.2f + 0.3f, rs()).norm()
      spawn(pos, d.mulf(6f + rf() * 8f), 0.9f + rf() * 0.9f, 0.14f + rf() * 0.14f, 0.1f, listOf(0f to SMOKE1, 0.7f to SMOKE2), gravity = 16f, peak = 0.05f)
    }
  }

  fun dust(pos: Vector3, power: Float = 1f) {
    repeat((4 * power).toInt().coerceIn(3, 12)) {
      val a = rf() * 6.2831f
      val v = Vector3(kotlin.math.cos(a) * (2f + rf() * 3f) * power, 0.4f + rf(), kotlin.math.sin(a) * (2f + rf() * 3f) * power)
      spawn(pos, v, 0.9f + rf() * 0.8f, 0.3f * power, 1.1f * power, listOf(0f to DUST), drag = 2f, gravity = -0.3f, peak = 0.45f)
    }
  }

  /** Bullet impact. [metal] = a mech was hit (sparks), otherwise sand. */
  fun impact(pos: Vector3, normal: Vector3?, metal: Boolean) {
    if (metal) {
      sparks(pos, 7, 7f, normal)
      spawn(pos, Vector3(0f, 0.5f, 0f), 0.1f, 0.2f, 0.06f, listOf(0f to WHITE, 0.3f to YELLOW), peak = 0.2f)
    } else {
      dust(pos, 0.5f)
      sparks(pos, 3, 4f)
    }
  }

  /** One puff of smoke that drifts up (missile trails, damaged parts). */
  fun smoke(pos: Vector3, size: Float = 0.3f, life: Float = 1.2f, dark: Boolean = true) {
    spawn(pos, Vector3(rs() * 0.3f, 0.7f + rf() * 0.5f, rs() * 0.3f), life, size * 0.6f, size * 2.2f, if (dark) SMOKE else listOf(0f to SMOKE2), drag = 1f, peak = 0.4f)
  }

  /** One flame lick (burning wrecks, flamethrower). */
  fun fire(pos: Vector3, size: Float = 0.4f) {
    spawn(pos.add(Vector3(rs() * 0.2f, 0f, rs() * 0.2f)), Vector3(rs() * 0.4f, 1.6f + rf(), rs() * 0.4f), 0.55f, size, size * 0.2f, FIRE, drag = 0.8f, peak = 0.25f)
  }

  /** Missile / rocket exhaust. */
  fun trail(pos: Vector3, dir: Vector3, energy: Boolean = false) {
    val d = dir.norm()
    spawn(pos, d.mulf(-3f), 0.18f, 0.16f, 0.05f, if (energy) listOf(0f to CYAN_W, 0.4f to CYAN) else listOf(0f to YELLOW, 0.4f to ORANGE), peak = 0.2f)
    if (!energy) spawn(pos, Vector3(rs() * 0.2f, 0.2f, rs() * 0.2f), 0.9f, 0.12f, 0.55f, SMOKE, drag = 1.5f, peak = 0.5f)
  }

  /** A short bright beam between two points (laser, arc, rail trace). */
  fun beam(a: Vector3, b: Vector3, color: Color4 = CYAN, width: Float = 0.05f, life: Float = 0.1f) {
    val d = Vector3(b.x - a.x, b.y - a.y, b.z - a.z)
    val len = kotlin.math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
    if (len < 0.01f) return
    val mid = Vector3((a.x + b.x) / 2f, (a.y + b.y) / 2f, (a.z + b.z) / 2f)
    val p = spawn(mid, Vector3(0f, 0f, 0f), life, width, width * 0.2f, listOf(0f to CYAN_W, 0.3f to color), peak = 0.1f) ?: return
    p.rot = lookAlong(d)
    p.s0 = Vector3(width, width, len / 2f)
    p.s1 = Vector3(width * 0.2f, width * 0.2f, len / 2f)
    apply(p)
  }

  /** Lightning-ish arc: a few jittered beam segments. */
  fun arc(a: Vector3, b: Vector3) {
    var prev = a
    val steps = 6
    for (i in 1..steps) {
      val t = i / steps.toFloat()
      val jitter = if (i == steps) 0f else 0.45f
      val pt = Vector3(a.x + (b.x - a.x) * t + rs() * jitter, a.y + (b.y - a.y) * t + rs() * jitter, a.z + (b.z - a.z) * t + rs() * jitter)
      beam(prev, pt, CYAN, 0.05f, 0.09f)
      prev = pt
    }
  }

  /** A small rising sparkle in [color] (pickup crates). */
  fun glint(pos: Vector3, color: Color4) {
    spawn(pos.add(Vector3(rs() * 0.5f, 0f, rs() * 0.5f)), Vector3(0f, 1.2f + rf(), 0f), 0.8f, 0.09f, 0.02f, listOf(0f to WHITE, 0.25f to color), drag = 0.5f, peak = 0.2f)
  }

  /** Thruster / jump-jet flame, call every frame while firing. */
  fun thruster(pos: Vector3, power: Float = 1f) {
    spawn(pos, Vector3(rs() * 0.5f, -5f * power, rs() * 0.5f), 0.22f, 0.3f * power, 0.08f, listOf(0f to CYAN_W, 0.2f to Color4(1f, 0.75f, 0.3f, 1f), 0.6f to ORANGE), drag = 1f, peak = 0.15f)
    if (rf() < 0.5f) dust(Vector3(pos.x, pos.y, pos.z), 0.4f)
  }
}
