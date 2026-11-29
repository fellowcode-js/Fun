package com.mechbuilder.vr

import android.view.InputDevice
import android.view.MotionEvent
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Query
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.ButtonBits
import com.meta.spatial.toolkit.AvatarBody
import com.meta.spatial.toolkit.Controller
import com.meta.spatial.toolkit.Transform
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.sqrt

/** One controller, read for this frame. */
class HandReading(val pose: Pose, val buttons: Int, val changed: Int) {
  fun isDown(mask: Int) = (buttons and mask) != 0
  /** True only on the frame the button went down. */
  fun justPressed(mask: Int) = (buttons and changed and mask) != 0
}

/**
 * How far the play space has been moved during this frame. Controller poses are sampled before our
 * systems run, so after walking or driving moves the view origin they lag by one step (about 14 cm
 * at a mech's top speed). [Body.read] applies this so hands, tools and cockpit controls line up.
 */
object RigMotion {
  private var delta: Pose? = null
  /** Called once per frame by the first system that moves the rig, before it moves it. */
  fun reset() { delta = null }
  /** Records a move of the whole play space: new world = [d] * old world. */
  fun moved(d: Pose) { delta = delta?.let { d * it } ?: d }
  fun apply(p: Pose): Pose = delta?.let { it * p } ?: p
}

object Body {
  fun avatar(): AvatarBody? =
      Query.where { has(AvatarBody.id) }
          .eval()
          .firstOrNull { it.isLocal() && it.getComponent<AvatarBody>().isPlayerControlled }
          ?.getComponent<AvatarBody>()

  fun read(body: AvatarBody, left: Boolean): HandReading? {
    val e = if (left) body.leftHand else body.rightHand
    if (!e.hasComponent<Transform>() || !e.hasComponent<Controller>()) return null
    val c = e.getComponent<Controller>()
    if (!c.isActive) return null
    return HandReading(RigMotion.apply(e.getComponent<Transform>().transform), c.buttonState, c.changedButtons)
  }
}

/**
 * Thumbstick values. The Spatial SDK only reports the stick as four digital direction bits
 * (ButtonThumbLU/LD/LL/LR), so walking falls back to that when no analog data is available.
 * [MechVrActivity] feeds analog values in from Android MotionEvents when the headset sends them.
 */
object Sticks {
  private const val FRESH_NS = 250_000_000L
  @Volatile private var analogLeftX = 0f
  @Volatile private var analogLeftY = 0f
  @Volatile private var analogRightX = 0f
  @Volatile private var analogStamp = 0L

  fun feed(event: MotionEvent) {
    val fromStick =
        (event.source and InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK ||
            (event.source and InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
    if (!fromStick || event.action != MotionEvent.ACTION_MOVE) return
    analogLeftX = event.getAxisValue(MotionEvent.AXIS_X)
    analogLeftY = -event.getAxisValue(MotionEvent.AXIS_Y) // Android reports up as negative
    analogRightX = event.getAxisValue(MotionEvent.AXIS_Z)
    analogStamp = System.nanoTime()
  }

  private fun fresh() = System.nanoTime() - analogStamp < FRESH_NS

  /** x = right, y = forward, each -1..1. */
  fun move(left: HandReading?): Pair<Float, Float> {
    if (fresh() && (abs(analogLeftX) > 0.01f || abs(analogLeftY) > 0.01f)) {
      var x = analogLeftX
      var y = analogLeftY
      val len = sqrt(x * x + y * y)
      if (len < VrConfig.STICK_DEADZONE) return Pair(0f, 0f)
      val scaled = ((len - VrConfig.STICK_DEADZONE) / (1f - VrConfig.STICK_DEADZONE)).coerceIn(0f, 1f)
      x = x / len * scaled
      y = y / len * scaled
      return Pair(x, y)
    }
    if (left == null) return Pair(0f, 0f)
    var x = (if (left.isDown(ButtonBits.ButtonThumbLR)) 1f else 0f) - (if (left.isDown(ButtonBits.ButtonThumbLL)) 1f else 0f)
    var y = (if (left.isDown(ButtonBits.ButtonThumbLU)) 1f else 0f) - (if (left.isDown(ButtonBits.ButtonThumbLD)) 1f else 0f)
    val len = sqrt(x * x + y * y)
    if (len > 1f) {
      x /= len
      y /= len
    }
    return Pair(x, y)
  }

  /** -1 = stick pushed left, +1 = pushed right, 0 = centred. */
  fun turn(right: HandReading?): Float {
    if (fresh() && abs(analogRightX) > 0.01f) {
      return when {
        analogRightX > 0.6f -> 1f
        analogRightX < -0.6f -> -1f
        else -> 0f
      }
    }
    if (right == null) return 0f
    return when {
      right.isDown(ButtonBits.ButtonThumbRR) -> 1f
      right.isDown(ButtonBits.ButtonThumbRL) -> -1f
      else -> 0f
    }
  }
}

// ---- small vector helpers (the SDK has no length() / yaw helper we can rely on) -----------------

fun Vector3.horizontalLength(): Float = sqrt(x * x + z * z)

/**
 * Rotation about the world Y axis that makes Vector3.Forward point along (dirX, dirZ).
 * Spatial SDK is left-handed, so the sign of a yaw is checked instead of assumed.
 */
fun yawFacing(dirX: Float, dirZ: Float): Quaternion {
  val yaw = Math.toDegrees(atan2(dirX.toDouble(), dirZ.toDouble())).toFloat()
  val a = Quaternion(0f, yaw, 0f)
  val f = a * Vector3.Forward
  return if (f.x * dirX + f.z * dirZ >= 0f) a else Quaternion(0f, -yaw, 0f)
}

/**
 * Where the hand frame (the controller handle, along +Y, through the fist) sits relative to the
 * controller pose the SDK reports (the aim pose at the front ring). Gloves and tools are modelled in
 * the hand frame. Tuning: VrConfig.HAND_*.
 */
/** Glove index fingertip (pointing) and palm centre in the hand frame, right hand; the left mirrors x. */
private val TIP_R = Vector3(0.0f, 0.03f, 0.108f)
private val PALM_R = Vector3(0.018f, 0.0f, 0.0f)

/** Where the glove's pointing index fingertip is, in world space, for a controller pose. */
fun fingertip(controller: Pose, left: Boolean): Vector3 {
  val p = if (left) Vector3(-TIP_R.x, TIP_R.y, TIP_R.z) else TIP_R
  return (controller * handLocal()) * p
}

/** The middle of the gloved fist, in world space (what grabs things). */
fun palm(controller: Pose, left: Boolean): Vector3 {
  val p = if (left) Vector3(-PALM_R.x, PALM_R.y, PALM_R.z) else PALM_R
  return (controller * handLocal()) * p
}

fun handLocal(): Pose {
  val t = Math.toRadians(VrConfig.HAND_TILT_DEGREES.toDouble())
  val tilt = Quaternion(kotlin.math.cos(t / 2).toFloat(), kotlin.math.sin(t / 2).toFloat(), 0f, 0f) // top leans forward
  return Pose(
      Vector3(0f, VrConfig.HAND_OFFSET_Y, VrConfig.HAND_OFFSET_Z),
      Quaternion(0f, VrConfig.MODEL_YAW_DEGREES, 0f) * tilt,
  )
}
