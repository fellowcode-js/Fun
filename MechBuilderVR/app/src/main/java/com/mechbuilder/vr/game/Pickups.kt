package com.mechbuilder.vr.game

import androidx.core.net.toUri
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.meta.spatial.core.Color4
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Transform
import kotlin.math.sin

/**
 * Supply crates on the map: repair (green), coolant (blue) and shield (cyan). Drive a mech over one to take it.
 * The host (or a solo player) decides who gets each crate; it comes back [RESPAWN] seconds later.
 */
class Pickups {
  companion object {
    const val RESPAWN = 25f
    const val RADIUS = 3.6f
    fun color(kind: String) = when (kind) {
      "repair" -> Color4(0.3f, 1f, 0.4f, 1f)
      "coolant" -> Color4(0.3f, 0.6f, 1f, 1f)
      else -> Color4(0.2f, 0.95f, 1f, 1f)
    }
    fun label(kind: String) = when (kind) { "repair" -> "Repair"; "coolant" -> "Coolant"; else -> "Overshield" }
  }

  private class Crate(val pos: Vector3, val kind: String, val e: Entity) {
    var up = true
    var timer = 0f
  }

  private val crates = ArrayList<Crate>()
  private var t = 0f
  private var glint = 0f

  fun load(spots: List<PickupSpot>) {
    clear()
    for (s in spots) {
      val e = Entity.create(
          listOf(
              Mesh("apk:///map/pickup_${s.kind}.glb".toUri(), hittable = MeshCollision.NoCollision),
              Transform(Pose(s.pos)),
              Scale(Vector3(1f, 1f, 1f)),
          ),
      )
      crates += Crate(s.pos, s.kind, e)
    }
  }

  val size get() = crates.size
  /** Where crate [i] sits (for the tactical map). */
  fun pos(i: Int): Vector3? = crates.getOrNull(i)?.pos
  fun kind(i: Int) = crates.getOrNull(i)?.kind ?: "repair"
  fun isUp(i: Int) = crates.getOrNull(i)?.up == true

  /** Nearest crate of [kind] that is up, for bots that want repairs. */
  fun nearest(kind: String, from: Vector3): Vector3? =
      crates.filter { it.up && it.kind == kind }.minByOrNull { val dx = it.pos.x - from.x; val dz = it.pos.z - from.z; dx * dx + dz * dz }?.pos

  /** Index of an available crate within reach of a mech standing at [p], or -1. */
  fun inReach(p: Vector3): Int {
    for ((i, c) in crates.withIndex()) {
      if (!c.up) continue
      val dx = c.pos.x - p.x; val dz = c.pos.z - p.z
      if (dx * dx + dz * dz < RADIUS * RADIUS && kotlin.math.abs(c.pos.y - p.y) < 4f) return i
    }
    return -1
  }

  /** Shows or hides a crate. [takenAt] plays the pickup effect. */
  fun set(i: Int, up: Boolean, effects: Boolean = true) {
    val c = crates.getOrNull(i) ?: return
    if (c.up == up) return
    c.up = up
    c.timer = if (up) 0f else RESPAWN
    c.e.setComponent(Scale(if (up) Vector3(1f, 1f, 1f) else Vector3(0f, 0f, 0f)))
    if (!effects) return
    if (up) {
      Vfx.shock(c.pos.add3(0f, 0.6f, 0f), 2.2f, energy = true)
      Sfx.play("power_up", c.pos, 0.5f, pitch = 0.8f, reach = 40f)
    } else {
      Vfx.shock(c.pos.add3(0f, 0.6f, 0f), 3.5f, energy = true)
      Vfx.sparks(c.pos.add3(0f, 0.8f, 0f), 14, 6f)
      Sfx.play("power_up", c.pos, 1f, reach = 50f)
    }
  }

  /**
   * Animates the crates. On the authority it also brings taken crates back; returns the indexes that respawned
   * this frame so they can be announced.
   */
  fun update(dt: Float, authority: Boolean): List<Int> {
    t += dt
    glint -= dt
    val back = ArrayList<Int>()
    val spin = Quaternion(0f, (t * 50f) % 360f, 0f)
    for ((i, c) in crates.withIndex()) {
      if (c.up) {
        c.e.setComponent(Transform(Pose(c.pos.add3(0f, 0.25f + 0.15f * sin(t * 2.2f + i), 0f), spin)))
        if (glint <= 0f) Vfx.glint(c.pos.add3(0f, 0.6f, 0f), color(c.kind))
      } else if (authority) {
        c.timer -= dt
        if (c.timer <= 0f) back += i
      }
    }
    if (glint <= 0f) glint = 0.35f
    return back
  }

  fun resetAll() { for (i in crates.indices) set(i, true, effects = false) }

  fun clear() {
    crates.forEach { it.e.destroy() }
    crates.clear()
  }

  private fun Vector3.add3(x: Float, y: Float, z: Float) = Vector3(this.x + x, this.y + y, this.z + z)
}
