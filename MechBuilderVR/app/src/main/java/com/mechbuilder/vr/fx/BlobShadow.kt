package com.mechbuilder.vr.fx

import androidx.core.net.toUri
import com.mechbuilder.vr.mech.Ground
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Transform

/**
 * A soft dark disc on the ground under something. Spatial SDK has no real-time shadows, so this is what keeps mechs
 * and pilots from looking like they float. The quad is unlit and alpha-blended (assets/fx/blob_shadow.glb).
 */
class BlobShadow(private var radius: Float) {
  private val e = Entity.create(
      listOf(
          Mesh("apk:///fx/blob_shadow.glb".toUri(), hittable = MeshCollision.NoCollision),
          Transform(Pose(Vector3(0f, -100f, 0f))),
          Scale(Vector3(radius * 2f, 1f, radius * 2f)),
      ),
  )

  /**
   * Puts the shadow under [p]. On the desert the ground height comes from the terrain; elsewhere (the hangar) the
   * object's own feet height is used. The shadow fades and shrinks while the object is in the air.
   */
  fun follow(p: Pose, yawOnly: Quaternion? = null) {
    val hasTerrain = Ground.sampler != null
    val gy = if (hasTerrain) Ground.y(p.t.x, p.t.z) else p.t.y
    val air = (p.t.y - gy).coerceAtLeast(0f)
    val k = (1f / (1f + air * 0.18f)).coerceIn(0.25f, 1f)
    val s = radius * 2f * (0.6f + 0.4f * k)
    e.setComponent(Transform(Pose(Vector3(p.t.x, gy + 0.035f, p.t.z), yawOnly ?: Quaternion(0f, 0f, 0f))))
    e.setComponent(Scale(Vector3(s, 1f, s * 0.92f)))
  }

  fun resize(r: Float) { radius = r }

  fun hide() { e.setComponent(Transform(Pose(Vector3(0f, -100f, 0f)))) }

  fun destroy() = e.destroy()
}
