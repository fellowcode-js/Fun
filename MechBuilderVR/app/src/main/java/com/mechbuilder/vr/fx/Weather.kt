package com.mechbuilder.vr.fx

import androidx.core.net.toUri
import com.mechbuilder.vr.Settings
import com.mechbuilder.vr.game.DesertMap
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.Stage
import com.meta.spatial.core.Color4
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Sphere
import com.meta.spatial.toolkit.Transform
import kotlin.math.sin

/**
 * Snowfall on Frost Rift: a few dozen flakes that drift down around the viewer and wrap round a box
 * that follows the head, so the air always looks full without simulating anything far away.
 * Off on other maps and when [Settings.weather] is switched off.
 */
class WeatherSystem : SystemBase() {
  private class Flake(val e: Entity, val ox: Float, val oy: Float, val oz: Float, val speed: Float, val phase: Float)

  private var flakes: List<Flake> = emptyList()
  private var t = 0f
  private var lastNs = 0L

  private fun active() = Settings.weather && GameState.stage == Stage.MATCH && DesertMap.current == "frost"

  private fun spawn(): List<Flake> {
    val rnd = java.util.Random(77)
    return List(FLAKES) {
      val e = Entity.create(
          listOf(
              Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
              Sphere(0.022f + rnd.nextFloat() * 0.018f),
              Material().apply { baseColor = Color4(0.96f, 0.98f, 1f, 1f); unlit = true },
              Transform(Pose(Vector3(0f, -200f, 0f))),
          ),
      )
      Flake(e, rnd.nextFloat() * W, rnd.nextFloat() * H, rnd.nextFloat() * W, 0.9f + rnd.nextFloat() * 1.1f, rnd.nextFloat() * 6.28f)
    }
  }

  private fun clear() { flakes.forEach { it.e.destroy() }; flakes = emptyList() }

  override fun execute() {
    if (!active()) { if (flakes.isNotEmpty()) clear(); return }
    if (flakes.isEmpty()) flakes = spawn()
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceIn(0f, 0.1f)
    lastNs = now
    t += dt
    val head = getScene().getViewerPose().t
    for (f in flakes) {
      // each flake falls at its own speed; the box is anchored to the head, so wrap the offset into it
      val y = ((f.oy - t * f.speed) % H + H) % H
      val x = ((f.ox + sin(t * 0.6f + f.phase) * 0.8f + t * 0.35f) % W + W) % W
      val z = ((f.oz + sin(t * 0.5f + f.phase * 1.7f) * 0.8f) % W + W) % W
      f.e.setComponent(Transform(Pose(Vector3(head.x - W / 2 + x, head.y - 5f + y, head.z - W / 2 + z))))
    }
  }

  companion object {
    const val FLAKES = 90
    const val W = 36f   // width and depth of the box around the head, metres
    const val H = 22f   // height
  }
}
