package com.mechbuilder.vr.mech

import android.graphics.Color
import androidx.core.net.toUri
import com.mechbuilder.vr.PlayerRig
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.Scene
import com.meta.spatial.runtime.SceneMaterial
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.SceneObjectSystem
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.Visible
import kotlin.math.abs
import kotlin.math.atan2

/**
 * Getting in and out of the cockpit: fade to black, move the player while nothing is visible, fade
 * back in. While black it measures the real head (standing or sitting, wherever it is in the play
 * space) and moves the play space so the eyes land exactly on the seat's eye point, facing the mech's
 * front. The result is kept as an offset in the mech's frame so driving keeps the head in place.
 */
class SeatTransition(private val rig: PlayerRig) {
  private enum class Phase { IDLE, OUT, SETTLE, IN }

  private var phase = Phase.IDLE
  private var t = 0f
  private var settleFrames = 0
  private var action: (() -> Unit)? = null
  private var target: (() -> Pose?)? = null // eye pose to calibrate to, or null (just restore)
  private var shell: Entity? = null
  private var material: SceneMaterial? = null

  /** Head offset from the seat eye point, in the mech's frame, and the yaw relation found while black. */
  var offsetLocal = Vector3(0f, 0f, 0f)
    private set
  var yawOffset = 0f
    private set
  /** +1 if the view-origin yaw turns the same way as Quaternion yaw; learned once, then remembered. */
  var yawSign = 1f
    private set
  private var signKnown = false
  private var lastErr = 0f
  private var yawStep = 0

  val busy get() = phase != Phase.IDLE
  /** True while the screen is fully covered (inputs are ignored then). */
  val dark get() = phase == Phase.SETTLE

  /**
   * Fade out, run [move] at full black, then (if [eye] is given) line the head up with it for a few
   * frames, then fade in.
   */
  fun start(move: () -> Unit, eye: (() -> Pose?)?) {
    if (busy) return
    action = move
    target = eye
    phase = Phase.OUT
    t = 0f
  }

  /** Abandons a fade in progress (the mech was destroyed or removed): nothing is moved and the screen clears. */
  fun cancel() {
    if (phase == Phase.IDLE) return
    phase = Phase.IDLE
    action = null
    shell?.setComponent(Visible(false))
  }

  fun update(dt: Float, scene: Scene, objects: SceneObjectSystem, mechYawDeg: Float, apply: () -> Unit) {
    if (phase == Phase.IDLE) return
    val head = scene.getViewerPose()
    val s = shell ?: Entity.create(
        listOf(
            Mesh("apk:///fx/fade_shell.glb".toUri(), hittable = MeshCollision.NoCollision),
            Transform(head),
            Visible(true),
        ),
    ).also { e ->
      shell = e
      objects.getSceneObject(e)?.thenAccept { so -> material = so.mesh?.getMaterial("fade") as? SceneMaterial }
    }
    s.setComponent(Transform(Pose(head.t)))
    s.setComponent(Visible(true))

    when (phase) {
      Phase.OUT -> {
        t += dt
        setAlpha(smooth(t / FADE_OUT))
        if (t >= FADE_OUT) {
          setAlpha(1f)
          action?.invoke()
          action = null
          phase = Phase.SETTLE
          settleFrames = 0
          yawStep = 0
        }
      }
      Phase.SETTLE -> {
        setAlpha(1f)
        settleFrames++
        val eye = target?.invoke()
        if (eye == null || settle(head, eye, mechYawDeg, apply) || settleFrames > MAX_SETTLE_FRAMES) {
          phase = Phase.IN
          t = 0f
        }
      }
      Phase.IN -> {
        t += dt
        setAlpha(1f - smooth(t / FADE_IN))
        if (t >= FADE_IN) {
          phase = Phase.IDLE
          s.setComponent(Visible(false))
        }
      }
      Phase.IDLE -> {}
    }
  }

  /** Where the play space should be while seated, given the mech's current eye pose. */
  fun rigFor(eye: Pose, mechYawDeg: Float) {
    val p = eye.t.add(eye.q * offsetLocal)
    rig.x = p.x; rig.y = p.y; rig.z = p.z
    rig.yawDegrees = yawOffset + yawSign * mechYawDeg
  }

  /** One calibration step. Returns true when the head is on the eye point and facing forward. */
  private fun settle(head: Pose, eye: Pose, mechYawDeg: Float, apply: () -> Unit): Boolean {
    // the view origin change can take a frame to show up in the head pose: act every other frame
    if (settleFrames % 2 == 1) return false
    val hf = head.q * Vector3(0f, 0f, 1f)
    val ef = eye.q * Vector3(0f, 0f, 1f)
    val err = wrap(yawOf(ef.x, ef.z) - yawOf(hf.x, hf.z))
    if (abs(err) > 1.5f) {
      if (yawStep > 0 && !signKnown && abs(err) > abs(lastErr) * 1.4f) {
        // turned the wrong way: the view-origin yaw runs opposite to Quaternion yaw
        yawSign = -yawSign
        signKnown = true
        rig.yawDegrees += err * yawSign
      } else {
        rig.yawDegrees += err * yawSign
        if (yawStep > 0) signKnown = true
      }
      lastErr = err
      yawStep++
      apply()
      return false
    }
    val d = eye.t.sub(head.t)
    if (d.x * d.x + d.y * d.y + d.z * d.z > 0.0004f) {
      rig.x += d.x; rig.y += d.y; rig.z += d.z
      apply()
      return false
    }
    // done: remember the relation so driving can keep it
    val off = Vector3(rig.x, rig.y, rig.z).sub(eye.t)
    offsetLocal = eye.q.inverse() * off
    yawOffset = rig.yawDegrees - yawSign * mechYawDeg
    return true
  }

  private fun setAlpha(a: Float) {
    runCatching { material?.setAlbedoColor(Color.valueOf(0f, 0f, 0f, a.coerceIn(0f, 1f))) }
  }

  private fun smooth(x: Float): Float {
    val c = x.coerceIn(0f, 1f)
    return c * c * (3f - 2f * c)
  }

  private fun yawOf(x: Float, z: Float) = Math.toDegrees(atan2(x.toDouble(), z.toDouble())).toFloat()

  private fun wrap(a: Float): Float {
    var r = a % 360f
    if (r > 180f) r -= 360f
    if (r < -180f) r += 360f
    return r
  }

  companion object {
    const val FADE_OUT = 0.22f
    const val FADE_IN = 0.35f
    const val MAX_SETTLE_FRAMES = 24

    /** Eye pose of a mech: seat point in world space, facing the mech's front. */
    fun eyePose(mech: Pose, seatLocal: Vector3): Pose = Pose(mech.t.add(mech.q * seatLocal), mech.q)
  }
}
