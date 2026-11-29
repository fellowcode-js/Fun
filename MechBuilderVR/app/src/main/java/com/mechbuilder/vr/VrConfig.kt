package com.mechbuilder.vr

import com.meta.spatial.runtime.ButtonBits

/** Every number you are likely to tune lives here. */
object VrConfig {
  // ---- walking -------------------------------------------------------------------------------
  const val WALK_SPEED = 2.4f // metres per second at full stick
  const val ACCELERATION = 14f // higher = snappier start/stop
  const val STICK_DEADZONE = 0.2f // analog stick only

  // ---- turning -------------------------------------------------------------------------------
  const val SNAP_TURN_DEGREES = 30f
  /** Flip to -1f if pushing the right stick right turns you left. */
  const val TURN_SIGN = 1f

  // ---- buttons -------------------------------------------------------------------------------
  /**
   * Left controller bottom face button. On Quest it is X (the left controller has no A button),
   * it sits where A does on the right controller.
   */
  val WHEEL_BUTTON = ButtonBits.ButtonX
  val BAY_BUTTON = ButtonBits.ButtonY
  /** Right controller A opens and closes the main menu. */
  val MENU_BUTTON = ButtonBits.ButtonA
  val WHEEL_CLOSE_BUTTON = ButtonBits.ButtonB // right controller B also closes the wheel
  val WHEEL_SELECT_BUTTON = ButtonBits.ButtonTriggerR
  val GRIP_BUTTON_LEFT = ButtonBits.ButtonSqueezeL
  val GRIP_BUTTON_RIGHT = ButtonBits.ButtonSqueezeR
  val TRIGGER_LEFT = ButtonBits.ButtonTriggerL
  val TRIGGER_RIGHT = ButtonBits.ButtonTriggerR
  val TRIGGER_TOUCH_LEFT = ButtonBits.ButtonTriggerLTouch
  val TRIGGER_TOUCH_RIGHT = ButtonBits.ButtonTriggerRTouch

  // ---- hands on the controllers ------------------------------------------------------------
  // Gloves and tools are modelled around the controller handle (handle along +Y through the fist).
  // The SDK reports the controller at its front ring, pointing where the ray points.
  /** How far the handle leans forward from upright when the ray is level. */
  const val HAND_TILT_DEGREES = 35f
  /** Handle centre relative to the controller pose, metres (y up, z forward). */
  const val HAND_OFFSET_Y = -0.035f
  const val HAND_OFFSET_Z = -0.055f
  /** Last-resort flip if gloves ever face backwards on a future SDK: 180f. */
  const val MODEL_YAW_DEGREES = 0f
  /** Seconds for a finger to go from open to a full fist. */
  const val FINGER_CURL_TIME = 0.11f

  // ---- wheel menu ----------------------------------------------------------------------------
  const val WHEEL_DISTANCE = 0.6f // metres in front of your head when opened
  const val WHEEL_DROP = 0.05f // metres below eye height
  const val WHEEL_RING_RADIUS = 0.15f // distance from centre to each slot
  const val WHEEL_SLOT_RADIUS = 0.058f
  const val WHEEL_BACKPLATE_RADIUS = 0.235f
  const val WHEEL_DEADZONE = 0.035f // pointing this close to the middle selects nothing
  const val WHEEL_MAX_POINT_RADIUS = 0.32f
  const val ICON_SIZE = 0.10f // longest side of a tool icon in the wheel

  // ---- mech --------------------------------------------------------------------------------
  /**
   * Mech parts are modelled with the front at -Z (glTF). The Spatial SDK converts glTF into its own
   * left-handed space, which flips Z, so part offsets are multiplied by this. If assembled parts
   * look mirrored front-to-back (arms behind the cockpit, backpack on the front), flip it to 1f.
   */
  const val GLTF_Z_SIGN = -1f
  /** A mech's top speed stat divided by this is its speed in metres per second (a stat of 60 runs at 10 m/s). */
  const val MECH_SPEED_DIVISOR = 6f
  const val MECH_SPAWN_DISTANCE = 9f
  /** Comfort: false makes the right stick turn the mech in 30-degree snaps instead of a smooth turn. */
  const val MECH_SMOOTH_TURN = true // metres in front of the player when the bay first opens

  // ---- cockpit controls ----------------------------------------------------------------------
  const val CONTROL_REACH = 0.11f // metres from a control's centre your hand can be and still use it
  /** Flip to -1f if dials turn the wrong way when you twist them. */
  const val DIAL_TURN_SIGN = 1f

  // ---- test arena ----------------------------------------------------------------------------
  const val ARENA_RADIUS = 30f
}
