package com.mechbuilder.vr.combat

import com.meta.spatial.core.Vector3
import kotlin.math.sqrt

/**
 * Solid map props as vertical cylinders (x, z, radius, top height), in Spatial SDK space.
 * Mechs are pushed out of them, shots stop on them and bots cannot see through them. Loaded with the map.
 */
object Obstacles {
  private var d = FloatArray(0) // x, z, r, top per obstacle
  val count get() = d.size / 4

  fun set(list: List<FloatArray>) {
    d = FloatArray(list.size * 4)
    list.forEachIndexed { i, c -> System.arraycopy(c, 0, d, i * 4, 4) }
  }

  fun clear() { d = FloatArray(0) }

  /** Moves a circle of [radius] at (x, z) out of every obstacle it overlaps. Returns the new (x, z). */
  fun push(x: Float, z: Float, radius: Float, feetY: Float = -1e9f): Pair<Float, Float> {
    var px = x; var pz = z
    var i = 0
    while (i < d.size) {
      val top = d[i + 3]
      if (feetY < top - 0.3f) { // you can stand on top of something lower than your feet
        val dx = px - d[i]; val dz = pz - d[i + 1]
        val min = d[i + 2] + radius
        val dd = dx * dx + dz * dz
        if (dd < min * min) {
          val l = sqrt(dd)
          if (l > 1e-4f) { px = d[i] + dx / l * min; pz = d[i + 1] + dz / l * min } else px = d[i] + min
        }
      }
      i += 4
    }
    return px to pz
  }

  /**
   * Distance along the ray from [a] in unit direction [dir] to the first obstacle it enters, or [max] if none.
   * The test is done in 2D and then checked against each obstacle's height.
   */
  fun rayDist(a: Vector3, dir: Vector3, max: Float): Float {
    var best = max
    val hx = dir.x; val hz = dir.z
    val hl2 = hx * hx + hz * hz
    if (hl2 < 1e-8f) return best
    var i = 0
    while (i < d.size) {
      val cx = d[i]; val cz = d[i + 1]; val r = d[i + 2]; val top = d[i + 3]
      i += 4
      val ox = a.x - cx; val oz = a.z - cz
      val b = ox * hx + oz * hz
      val c = ox * ox + oz * oz - r * r
      if (c < 0f) continue // starting inside one (e.g. a mech standing behind a wall edge): ignore it
      val disc = b * b - hl2 * c
      if (disc < 0f) continue
      val t = (-b - sqrt(disc)) / hl2
      if (t < 0f || t >= best) continue
      val y = a.y + dir.y * t
      if (y > top) continue
      best = t
    }
    // the ground itself blocks too: dunes, hills and canyon walls on the big map
    val g = groundHit(a, dir, best)
    return if (g < best) g else best
  }

  /** Distance along the ray to where it first goes under the terrain, or [max]. Marches 1.5 m steps, then bisects. */
  fun groundHit(a: Vector3, dir: Vector3, max: Float): Float {
    if (com.mechbuilder.vr.mech.Ground.sampler == null) return max
    fun under(t: Float) = a.y + dir.y * t < com.mechbuilder.vr.mech.Ground.y(a.x + dir.x * t, a.z + dir.z * t) - 0.05f
    if (under(0f)) return max // starting below the sampled ground (a muzzle in a hollow): don't block
    var t0 = 0f
    var t = 1.5f
    while (t0 < max) {
      val tt = if (t > max) max else t
      if (under(tt)) {
        var lo = t0; var hi = tt
        repeat(6) { val mid = (lo + hi) * 0.5f; if (under(mid)) hi = mid else lo = mid }
        return hi
      }
      t0 = tt; t += 1.5f
    }
    return max
  }

  /** First point where the segment a->b enters an obstacle, or null. */
  fun segmentHit(a: Vector3, b: Vector3): Vector3? {
    val dx = b.x - a.x; val dy = b.y - a.y; val dz = b.z - a.z
    val len = sqrt(dx * dx + dy * dy + dz * dz)
    if (len < 1e-4f) return null
    val dir = Vector3(dx / len, dy / len, dz / len)
    val t = rayDist(a, dir, len)
    return if (t < len) Vector3(a.x + dir.x * t, a.y + dir.y * t, a.z + dir.z * t) else null
  }

  fun lineOfSight(a: Vector3, b: Vector3) = segmentHit(a, b) == null
}

/** The playable area of the loaded map and the spawn-pad rule everyone shares (players, bots, respawns). */
object Arena {
  /** Mechs are held inside this radius round the map centre. Set by the map loader. */
  var radius = 160f

  /** A named part of the map, for the HUD ("Refinery", "Ghost Town" ...). Positions in Spatial SDK space. */
  class Zone(val name: String, val x: Float, val z: Float, val r: Float)
  var zones: List<Zone> = emptyList()

  fun zoneAt(x: Float, z: Float): String {
    var best: Zone? = null; var bd = Float.MAX_VALUE
    for (zn in zones) {
      val d = kotlin.math.hypot(x - zn.x, z - zn.z) - zn.r
      if (d < bd) { bd = d; best = zn }
    }
    return if (best != null && bd < 60f) best.name else "Open desert"
  }

  /**
   * Picks a pad on a big map: not on top of an enemy (at least [minFoe] m away), ideally about [ideal] m from the
   * nearest one so the fight starts soon, and close to teammates when there are any. Returns an index into [pads].
   */
  fun choosePad(pads: List<Vector3>, foes: List<Vector3>, friends: List<Vector3>, ideal: Float = 150f, minFoe: Float = 70f): Int {
    if (pads.isEmpty()) return 0
    var best = 0; var bs = -Float.MAX_VALUE
    for ((i, p) in pads.withIndex()) {
      val dE = foes.minOfOrNull { kotlin.math.hypot(it.x - p.x, it.z - p.z) }
      val dF = friends.minOfOrNull { kotlin.math.hypot(it.x - p.x, it.z - p.z) }
      var s = 0f
      if (dE != null) s += if (dE < minFoe) -1000f + dE else -kotlin.math.abs(dE - ideal) * 0.6f
      if (dF != null) s -= 0.35f * dF
      s += ((i * 7919) % 13) * 0.01f // stable tie-break
      if (s > bs) { bs = s; best = i }
    }
    return best
  }
}
