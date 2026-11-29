package com.mechbuilder.vr

import androidx.core.net.toUri
import com.meta.spatial.core.Color4
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Sphere
import com.meta.spatial.toolkit.Transform
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * The radial inventory wheel.
 *
 *  - Press the left face button (VrConfig.WHEEL_BUTTON) to open it in front of you.
 *  - Point with the RIGHT controller at a slot: it lights up and the icon spins.
 *  - Right trigger picks the highlighted tool and closes the wheel.
 *  - Left face button again (or right B) closes it without picking.
 *
 * Slots come from [Inventory.items], so anything added to the inventory shows up automatically.
 */
class WheelMenuSystem : SystemBase() {
  private class Slot(val tool: ToolDef, val disc: Entity, val icon: Entity, val localX: Float, val localY: Float)

  private val idleColor = Color4(0.10f, 0.11f, 0.13f, 1f)
  private val hotColor = Color4(0.97f, 0.44f, 0.06f, 1f)
  private val plateColor = Color4(0.04f, 0.05f, 0.06f, 1f)

  private var isOpen = false
  private var slots = emptyList<Slot>()
  private var plate: Entity? = null
  private var cursor: Entity? = null
  private var highlighted = -1

  // wheel basis, fixed at the moment it opens
  private var center = Vector3(0f, 0f, 0f)
  private var right = Vector3(1f, 0f, 0f)
  private var fwd = Vector3(0f, 0f, 1f)
  private var rot = Quaternion(0f, 0f, 0f)
  private var spin = 0f
  private var lastNs = 0L

  override fun execute() {
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceAtMost(0.05f)
    lastNs = now

    val body = Body.avatar() ?: return
    val leftHand = Body.read(body, left = true)
    val rightHand = Body.read(body, left = false)

    if (!isOpen) {
      if (leftHand != null && leftHand.justPressed(VrConfig.WHEEL_BUTTON)) open()
      return
    }

    if ((leftHand != null && leftHand.justPressed(VrConfig.WHEEL_BUTTON)) ||
        (rightHand != null && rightHand.justPressed(VrConfig.WHEEL_CLOSE_BUTTON))) {
      close()
      return
    }

    spin = (spin + 140f * dt) % 360f
    updatePointing(rightHand)

    if (rightHand != null && rightHand.justPressed(VrConfig.WHEEL_SELECT_BUTTON) && highlighted >= 0) {
      Inventory.equip(slots[highlighted].tool)
      close()
    }
  }

  // ---- open / close ---------------------------------------------------------------------------

  private fun at(x: Float, y: Float, z: Float): Vector3 = center + right * x + Vector3.Up * y + fwd * z

  private fun open() {
    val items = Inventory.items
    if (items.isEmpty()) return

    val head = getScene().getViewerPose()
    val look = head.q * Vector3.Forward
    val len = look.horizontalLength()
    val fx = if (len > 0.05f) look.x / len else 0f
    val fz = if (len > 0.05f) look.z / len else 1f
    fwd = Vector3(fx, 0f, fz)
    right = Vector3(fz, 0f, -fx) // left-handed: right = up x forward
    rot = yawFacing(fx, fz)
    center = head.t + fwd * VrConfig.WHEEL_DISTANCE + Vector3(0f, -VrConfig.WHEEL_DROP, 0f)

    plate = disc(VrConfig.WHEEL_BACKPLATE_RADIUS, 0.004f, plateColor, at(0f, 0f, 0.012f))
    cursor = Entity.create(
        listOf(
            Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
            Sphere(0.011f),
            Material().apply {
              baseColor = Color4(0.2f, 0.9f, 1f, 1f)
              unlit = true
            },
            Transform(Pose(center, rot)),
            com.meta.spatial.toolkit.Visible(false),
        ),
    )

    val step = 360.0 / items.size
    slots = items.mapIndexed { i, tool ->
      val a = Math.toRadians(90.0 - i * step) // first item at the top, going clockwise
      val lx = (cos(a) * VrConfig.WHEEL_RING_RADIUS).toFloat()
      val ly = (sin(a) * VrConfig.WHEEL_RING_RADIUS).toFloat()
      val d = disc(VrConfig.WHEEL_SLOT_RADIUS, 0.006f, idleColor, at(lx, ly, 0.004f))
      val iconScale = VrConfig.ICON_SIZE / tool.longestSideMetres
      val icon = Entity.create(
          listOf(
              Mesh("apk:///${tool.asset}".toUri(), hittable = MeshCollision.NoCollision),
              Scale(Vector3(iconScale, iconScale, iconScale)),
              Transform(Pose(at(lx, ly, -0.02f), rot * Quaternion(0f, 90f, 0f))),
          ),
      )
      Slot(tool, d, icon, lx, ly)
    }
    highlighted = -1
    spin = 0f
    isOpen = true
  }

  private fun close() {
    slots.forEach {
      it.disc.destroy()
      it.icon.destroy()
    }
    slots = emptyList()
    plate?.destroy()
    cursor?.destroy()
    plate = null
    cursor = null
    highlighted = -1
    isOpen = false
  }

  /** A flat round disc, built from a squashed sphere so no extra mesh asset is needed. */
  private fun disc(radius: Float, thickness: Float, color: Color4, position: Vector3): Entity =
      Entity.create(
          listOf(
              Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
              Sphere(1f),
              Scale(Vector3(radius, radius, thickness)),
              Material().apply {
                baseColor = color
                unlit = true
              },
              Transform(Pose(position, rot)),
          ),
      )

  // ---- pointing -------------------------------------------------------------------------------

  private fun updatePointing(rightHand: HandReading?) {
    var hit = -1
    var hitPoint: Vector3? = null

    if (rightHand != null) {
      val origin = rightHand.pose.t
      val dir = rightHand.pose.q * Vector3.Forward
      val denom = dir.dot(fwd)
      if (kotlin.math.abs(denom) > 1e-4f) {
        val t = (center - origin).dot(fwd) / denom
        if (t > 0f) {
          val p = origin + dir * t
          val rel = p - center
          val lx = rel.dot(right)
          val ly = rel.y
          val dist = sqrt(lx * lx + ly * ly)
          hitPoint = p
          if (dist > VrConfig.WHEEL_DEADZONE && dist < VrConfig.WHEEL_MAX_POINT_RADIUS) {
            hit = nearestSlot(lx, ly)
          }
        }
      }
    }

    cursor?.let { c ->
      if (hitPoint != null) {
        c.setComponent(Transform(Pose(hitPoint - fwd * 0.02f, rot)))
        c.setComponent(com.meta.spatial.toolkit.Visible(true))
      } else {
        c.setComponent(com.meta.spatial.toolkit.Visible(false))
      }
    }

    if (hit != highlighted) {
      if (highlighted >= 0) paintSlot(slots[highlighted], false)
      if (hit >= 0) paintSlot(slots[hit], true)
      highlighted = hit
    }
    if (highlighted >= 0) {
      val s = slots[highlighted]
      val k = VrConfig.ICON_SIZE / s.tool.longestSideMetres * 1.3f
      s.icon.setComponent(Scale(Vector3(k, k, k)))
      s.icon.setComponent(Transform(Pose(at(s.localX, s.localY, -0.03f), rot * Quaternion(0f, 90f + spin, 0f))))
    }
  }

  private fun nearestSlot(lx: Float, ly: Float): Int {
    val angle = Math.toDegrees(atan2(ly.toDouble(), lx.toDouble())) // 0 = right, 90 = up
    val step = 360.0 / slots.size
    // slot i sits at 90 - i*step; find the closest
    var best = 0
    var bestDiff = Double.MAX_VALUE
    for (i in slots.indices) {
      var d = (angle - (90.0 - i * step)) % 360.0
      if (d > 180.0) d -= 360.0
      if (d < -180.0) d += 360.0
      if (kotlin.math.abs(d) < bestDiff) {
        bestDiff = kotlin.math.abs(d)
        best = i
      }
    }
    return best
  }

  private fun paintSlot(slot: Slot, on: Boolean) {
    val r = if (on) VrConfig.WHEEL_SLOT_RADIUS * 1.12f else VrConfig.WHEEL_SLOT_RADIUS
    slot.disc.setComponent(Scale(Vector3(r, r, 0.006f)))
    slot.disc.setComponent(Material().apply {
      baseColor = if (on) hotColor else idleColor
      unlit = true
    })
    if (!on) {
      val k = VrConfig.ICON_SIZE / slot.tool.longestSideMetres
      slot.icon.setComponent(Scale(Vector3(k, k, k)))
      slot.icon.setComponent(Transform(Pose(at(slot.localX, slot.localY, -0.02f), rot * Quaternion(0f, 90f, 0f))))
    }
  }
}
