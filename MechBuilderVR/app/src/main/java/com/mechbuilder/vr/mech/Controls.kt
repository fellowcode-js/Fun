package com.mechbuilder.vr.mech

import com.meta.spatial.core.Vector3
import org.json.JSONArray
import org.json.JSONObject

/** The kinds of cockpit control. Inputs write a variable named after the control's id; outputs read one. */
enum class ControlType(val id: String, val label: String, val output: Boolean, val hint: String) {
  BUTTON("button", "Button", false, "Hold trigger on it. 1 while held (or latched)."),
  SWITCH("switch", "Toggle switch", false, "Trigger flips it. 0 or 1."),
  LEVER("lever", "Throttle lever", false, "Grip and push. 0 to 1."),
  DIAL("dial", "Dial", false, "Grip and twist. 0 to 1."),
  SLIDER("slider", "Slider", false, "Grip and slide. 0 to 1."),
  STICK("stick", "Joystick", false, "Grip and tilt. id.x and id.y, -1 to 1."),
  PEDAL("pedal", "Pedal", false, "Grip to press. 0 to 1."),
  SCREEN("screen", "Gauge screen", true, "Bar that fills with a variable."),
  LAMP("lamp", "Lamp", true, "Lights up when its variable is on."),
}

/** Cap and lamp colours, matching the ctl_button_cap_* / ctl_lamp_glow_* models. */
val CONTROL_COLORS = listOf("red", "green", "yellow", "blue", "white")

/**
 * One control in the cockpit. Any number of them can exist in a blueprint.
 *
 * [pos] and [rot] are relative to the pilot's seat point in the mech's own space (+Z forward, +Y up,
 * pitch/yaw/roll in degrees). The control's mounting surface faces its local +Y.
 * [bind] is the variable an output control shows; [max] is the value that fills a gauge.
 */
data class ControlDef(
    val id: String,
    val type: ControlType,
    val pos: Vector3,
    val rot: Vector3 = Vector3(0f, 0f, 0f),
    val color: String = "red",
    val label: String = "",
    val bind: String = "",
    val max: Float = 100f,
    val latch: Boolean = false,
) {
  /** The script variables this control writes. */
  val variables: List<String> get() = if (type == ControlType.STICK) listOf(id, "$id.x", "$id.y") else if (type.output) emptyList() else listOf(id)

  fun toJson(): JSONObject = JSONObject().apply {
    put("id", id); put("t", type.id); put("c", color); put("l", label); put("b", bind); put("m", max.toDouble()); put("latch", latch)
    put("p", JSONArray(listOf(pos.x, pos.y, pos.z).map { it.toDouble() }))
    put("r", JSONArray(listOf(rot.x, rot.y, rot.z).map { it.toDouble() }))
  }

  companion object {
    private fun v(a: JSONArray?) = if (a == null || a.length() < 3) Vector3(0f, 0f, 0f) else Vector3(a.getDouble(0).toFloat(), a.getDouble(1).toFloat(), a.getDouble(2).toFloat())

    fun fromJson(o: JSONObject): ControlDef? {
      val t = ControlType.values().firstOrNull { it.id == o.optString("t") } ?: return null
      return ControlDef(
          o.optString("id", "").ifBlank { return null }, t, v(o.optJSONArray("p")), v(o.optJSONArray("r")),
          o.optString("c", "red"), o.optString("l", ""), o.optString("b", ""), o.optDouble("m", 100.0).toFloat(), o.optBoolean("latch", false),
      )
    }

    private val RESERVED = setOf(
        "on", "every", "always", "when", "def", "let", "if", "else", "repeat", "after", "return", "and", "or", "not", "true", "false",
        "time", "dt", "pi", "start", "press", "release", "change",
    )

    /** Makes a legal script name: lower case letters, digits and underscores, starting with a letter. */
    fun cleanId(raw: String): String {
      var s = raw.lowercase().replace(Regex("[^a-z0-9_]"), "_").trim('_')
      if (s.isEmpty() || !s[0].isLetter()) s = "c_$s".trimEnd('_')
      if (s in RESERVED) s += "_1"
      return s
    }

    /** A free id like button1, button2 ... */
    fun freshId(type: ControlType, taken: Collection<String>): String {
      var n = 1
      while ("${type.id}$n" in taken) n++
      return "${type.id}$n"
    }
  }
}

object ControlDefaults {
  /** A new control starts about 40 cm in front of and 45 cm below the pilot's eyes, spread out so they don't stack. */
  fun place(type: ControlType, existing: List<ControlDef>): ControlDef {
    val n = existing.size
    val col = n % 5
    val row = (n / 5) % 3
    val pos = Vector3(-0.32f + col * 0.16f, -0.50f - row * 0.0f, 0.35f + row * 0.18f)
    val color = CONTROL_COLORS[n % CONTROL_COLORS.size]
    return ControlDef(ControlDef.freshId(type, existing.map { it.id }), type, pos, Vector3(0f, 0f, 0f), color, type.label)
  }

  val DEFAULT_CONTROLS = listOf(
      ControlDef("fire_l", ControlType.BUTTON, Vector3(-0.22f, -0.50f, 0.42f), Vector3(0f, 0f, 0f), "red", "Fire L"),
      ControlDef("fire_r", ControlType.BUTTON, Vector3(0.22f, -0.50f, 0.42f), Vector3(0f, 0f, 0f), "red", "Fire R"),
      ControlDef("shield_sw", ControlType.SWITCH, Vector3(0.00f, -0.50f, 0.40f), Vector3(0f, 0f, 0f), "yellow", "Vent"),
      ControlDef("heat_lamp", ControlType.LAMP, Vector3(0.00f, -0.50f, 0.52f), Vector3(0f, 0f, 0f), "red", "Heat", bind = "warn"),
      ControlDef("heat_gauge", ControlType.SCREEN, Vector3(0.00f, -0.47f, 0.64f), Vector3(-25f, 0f, 0f), "blue", "Heat", bind = "heat", max = 100f),
  )

  const val DEFAULT_SCRIPT = """// Your mech's brain. Controls are variables named after their id.
// Buttons and switches are 0 or 1. Levers, dials and sliders are 0 to 1.
// Anything you assign becomes a variable parts and lamps can be linked to.

// hold the trigger buttons to keep firing (each weapon has its own cooldown)
always { if fire_l { fire(LEFT) } }
always { if fire_r { fire(RIGHT) } }

// the vent switch dumps heat faster (the game reads the variable called vent)
always { vent = shield_sw }

// the warning lamp lights when heat is over 70 percent
always { warn = heat_pct > 70 }

// sensors you can read: hp, heat, heat_cap, heat_pct, power, mass, armor, players,
// shield, alive, and damage per part: cockpit_pct, legs_pct, arml_pct, armr_pct, back_pct (0 to 100),
// ammo_l, ammo_r, ammo_sl, ammo_sr, ammo_back, reloading, locked, burning, dash_ready, flares_ready
// functions: fire(SLOT), reload(SLOT), dash(), flares()   SLOT = LEFT RIGHT SHOULDER_L SHOULDER_R BACK ALL
//
// CONTROLLER: while this script does not mention trig_l, trig_r, grip_l, grip_r, btn_a, btn_b, btn_x,
// stick_l or stick_r, the default bindings drive the mech: triggers fire the arms, grips fire the shoulders
// (right grip also the backpack), A dashes, B jumps, X drops flares, left stick click reloads.
// Always on, script or not: hold the right stick in while pushing forward for Overdrive (faster, builds heat),
// left menu button opens the tactical map of the whole battlefield.
// Use any of those names and you take over, e.g.:
//   always { if trig_r and not reloading { fire(RIGHT) } }
//   on press btn_a { dash() }
"""
}

/** All names the script editor should treat as known controls. */
fun controlInputNames(controls: List<ControlDef>): Set<String> = controls.flatMap { it.variables }.toSet()
