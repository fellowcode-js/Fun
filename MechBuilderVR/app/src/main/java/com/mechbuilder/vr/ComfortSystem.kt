package com.mechbuilder.vr

import androidx.core.net.toUri
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.Visible
import kotlin.math.max

/** What the vignette reacts to. Walking, driving and turning systems add to it each frame (0..1 each). */
object Comfort {
  @Volatile var walk = 0f
  @Volatile var drive = 0f
  @Volatile var turn = 0f
  fun frameReset() { walk = 0f; drive = 0f; turn = 0f }
  val motion get() = max(walk, max(drive, turn))
}

/**
 * Comfort vignette: a head-locked set of black rings that closes in while you move or turn, then opens
 * again when you stop. Strength comes from [Settings.vignette]; "Off" hides it entirely.
 */
class ComfortSystem : SystemBase() {
  private var ring: Entity? = null
  private var amount = 0f
  private var lastNs = 0L
  private var shown = false

  override fun execute() {
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceIn(0f, 0.1f)
    lastNs = now
    val strength = when (Settings.vignette) { 1 -> 0.45f; 2 -> 1f; else -> 0f }
    val target = (Comfort.motion * strength).coerceIn(0f, 1f)
    // closes quickly, opens slowly (opening too fast feels like a flicker)
    val rate = if (target > amount) 7f else 2.2f
    amount += (target - amount) * (rate * dt).coerceAtMost(1f)
    Comfort.frameReset() // systems that run before us next frame write fresh values

    val wantShown = strength > 0f && amount > 0.02f
    if (!wantShown) {
      if (shown) { ring?.setComponent(Visible(false)); shown = false }
      return
    }
    val e = ring ?: Entity.create(
        listOf(
            Mesh("apk:///fx/vignette.glb".toUri(), hittable = MeshCollision.NoCollision),
            Transform(Pose(Vector3(0f, -100f, 0f))),
            Scale(Vector3(1f, 1f, 1f)),
            Visible(false),
        ),
    ).also { ring = it }
    val head = getScene().getViewerPose()
    val s = 1f - 0.55f * amount // aperture scale: 1 = barely there, 0.45 = tunnel
    e.setComponent(Transform(head))
    e.setComponent(Scale(Vector3(s, s, 1f)))
    if (!shown) { e.setComponent(Visible(true)); shown = true }
  }
}
