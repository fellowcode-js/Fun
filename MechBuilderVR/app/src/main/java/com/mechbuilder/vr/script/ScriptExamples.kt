package com.mechbuilder.vr.script

/** Ready-made scripts the logic editor offers. Each one is compiled in the unit tests, so they stay valid. */
class ScriptExample(val title: String, val code: String)

object ScriptExamples {
  val ALL = listOf(
      ScriptExample(
          "Hold to auto-fire",
          """// hold the button to keep firing; the weapon's own fire rate limits it
always { if fire_l { fire(LEFT) } }""",
      ),
      ScriptExample(
          "Three-shot burst",
          """on press fire_r {
  fire(RIGHT)
  after 0.15 { fire(RIGHT) }
  after 0.30 { fire(RIGHT) }
}""",
      ),
      ScriptExample(
          "Vent switch and heat lamp",
          """// the game reads 'vent': 1 dumps heat much faster
always {
  vent = shield_sw
  warn = heat_pct > 70
}""",
      ),
      ScriptExample(
          "Overheat lockout",
          """when heat_pct > 95 {
  say("OVERHEAT")
  lock = 1
}
when heat_pct < 40 { lock = 0 }
always { if fire_l and not lock { fire(LEFT) } }""",
      ),
      ScriptExample(
          "Smooth wing flaps",
          """// in the Workshop link a wing shape to 'flap' (Swing, 40 degrees)
// 'throttle' is a lever control
always { approach(flap, throttle, 1.5) }""",
      ),
      ScriptExample(
          "Hatch that opens and closes",
          """// link a hatch shape to 'hatch' (Slide up/down)
on press hatch_btn { toggle(hatch_open) }
always { approach(hatch, hatch_open, 1) }""",
      ),
      ScriptExample(
          "Spinning radar",
          """// link a dish shape to 'radar' (Spin Y, 120 degrees per second)
on start { radar = 1 }""",
      ),
      ScriptExample(
          "Blinking light bar",
          """// link lights to 'blink' (Show when on)
always { blink = pulse(0.5) }""",
      ),
      ScriptExample(
          "Joystick-aimed turret",
          """// link a turret shape to 'aim' (Swing turn, 45 degrees)
always { approach(aim, stick1.x, 3) }""",
      ),
      ScriptExample(
          "Salvo of any size",
          """def salvo(n) {
  repeat n { after i * 0.12 { fire(ALL) } }
}
on press fire_r { salvo(4) }""",
      ),
  )
}
