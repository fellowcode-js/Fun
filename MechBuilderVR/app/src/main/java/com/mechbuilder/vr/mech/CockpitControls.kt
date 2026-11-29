package com.mechbuilder.vr.mech

import androidx.core.net.toUri
import com.mechbuilder.vr.HandReading
import com.mechbuilder.vr.Haptics
import com.mechbuilder.vr.fingertip
import com.mechbuilder.vr.palm
import com.mechbuilder.vr.TILT_FWD_SIGN
import com.mechbuilder.vr.TILT_RIGHT_SIGN
import com.mechbuilder.vr.VrConfig
import com.mechbuilder.vr.add
import com.mechbuilder.vr.dot
import com.mechbuilder.vr.len
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.sub
import com.mechbuilder.vr.wrapDeg
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.TransformParent
import com.meta.spatial.toolkit.Visible
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 * The player's cockpit controls: draws them, lets the hands use them, and feeds their values to the
 * script as variables named after each control's id.
 *
 * How hands use controls (hover = your hand is within [VrConfig.CONTROL_REACH] of the control):
 *  - button: push it with your index fingertip (or hold the trigger next to it). With "latch" on, each press flips it.
 *  - switch: flick it with your fingertip (or tap the trigger next to it).
 *  - lever, slider, joystick, pedal: squeeze the grip to hold it and move your hand; dial: grip and twist your wrist.
 *  - a cyan ring shows what each hand can use, orange while held; the controller clicks and ticks through detents.
 *  - Move mode (a button on the Controls page): squeeze the grip near any control to carry it somewhere else.
 *
 * Positions are stored relative to the pilot's seat in the mech's space, so controls follow the cockpit.
 * All maths uses forward rotations only (axes of each control are rotated out and dotted with the hand),
 * so it does not depend on inverse-quaternion helpers.
 */
class CockpitControls(private val brain: MechBrain) {
  companion object {
    /** Button cap top above the control origin, and how far it travels. */
    const val BUTTON_TOP = 0.048f
    const val BUTTON_TRAVEL = 0.012f
    /** How close the fingertip must be to a button or switch to count as touching it. */
    const val POKE_REACH = 0.06f
  }

  private val near = booleanArrayOf(false, false)
  /** True while that hand is on or next to a cockpit control, so the default bindings do not also fire weapons. */
  fun handBusy(left: Boolean) = near[if (left) 0 else 1]
  private class Live(val def: ControlDef, val root: Entity, val base: Entity, val mover: Entity?, val glow: Entity?, val bar: Entity?) {
    var value = 0f        // 0..1 for most controls; 0/1 for button, switch and lamp
    var x = 0f            // stick only: -1..1
    var y = 0f
    var on = false        // switch state, or latched button
    var held = false      // button: any hand holding the trigger on it right now
    var wasHeld = false
    var grabHand = -1     // -1 = nobody, 0 = left, 1 = right
    var startValue = 0f
    var startX = 0f
    var startY = 0f
    var startLocal = Vector3(0f, 0f, 0f)
    var startAngle = 0f
    var moveOffset = Vector3(0f, 0f, 0f) // move mode: control position minus hand position, world space
    var moving = false
    var sent = FloatArray(3) { Float.NaN }
    var poke = 0f         // button: how far a fingertip pushes the cap down (m)
    val pokeArmed = booleanArrayOf(false, false) // switch: fingertip already inside the flick zone
    var flipAfter = 0L
    var pressHand = 1     // which hand last pressed this button
  }

  private val live = ArrayList<Live>()
  private var generationSeen = -1
  private var visible = false

  val count get() = live.size

  // ---- building -----------------------------------------------------------------------------------

  private fun model(path: String, parent: Entity, pose: Pose = Pose(Vector3(0f, 0f, 0f)), scale: Vector3? = null): Entity =
      if (scale != null) {
        Entity.create(listOf(Mesh("apk:///$path".toUri(), hittable = MeshCollision.NoCollision), Transform(pose), Scale(scale), TransformParent(parent)))
      } else {
        Entity.create(listOf(Mesh("apk:///$path".toUri(), hittable = MeshCollision.NoCollision), Transform(pose), TransformParent(parent)))
      }

  fun rebuild(bp: MechBlueprint, mech: Pose, seatLocal: Vector3, show: Boolean) {
    destroy()
    visible = show
    if (!show) return
    for (def in bp.controls) {
      val root = Entity.create(listOf(Transform(worldPose(def, mech, seatLocal))))
      val t = def.type
      val col = if (def.color in CONTROL_COLORS) def.color else "red"
      var mover: Entity? = null
      var glow: Entity? = null
      var bar: Entity? = null
      val base: Entity = when (t) {
        ControlType.BUTTON -> { mover = model("controls/ctl_button_cap_$col.glb", root); model("controls/ctl_button_base.glb", root) }
        ControlType.SWITCH -> { mover = model("controls/ctl_switch_lever.glb", root); model("controls/ctl_switch_base.glb", root) }
        ControlType.LEVER -> { mover = model("controls/ctl_lever_stick.glb", root); model("controls/ctl_lever_base.glb", root) }
        ControlType.DIAL -> { mover = model("controls/ctl_dial_knob.glb", root); model("controls/ctl_dial_base.glb", root) }
        ControlType.SLIDER -> { mover = model("controls/ctl_slider_knob.glb", root); model("controls/ctl_slider_base.glb", root) }
        ControlType.STICK -> { mover = model("controls/ctl_stick_grip.glb", root); model("controls/ctl_stick_base.glb", root) }
        ControlType.PEDAL -> { mover = model("controls/ctl_pedal_plate.glb", root); model("controls/ctl_pedal_base.glb", root) }
        ControlType.SCREEN -> {
          val layer = when (col) { "red" -> "glow_red"; "yellow", "green" -> "glow_hot"; else -> "glow_cyan" }
          bar = model("prims/box_$layer.glb", root, Pose(Vector3(0f, 0.021f, 0f)), Vector3(0.001f, 0.004f, 0.02f))
          model("controls/ctl_screen.glb", root)
        }
        ControlType.LAMP -> { glow = model("controls/ctl_lamp_glow_$col.glb", root); model("controls/ctl_lamp_base.glb", root) }
      }
      live += Live(def, root, base, mover, glow, bar)
    }
    generationSeen = -1
  }

  fun destroy() {
    for (l in live) {
      listOfNotNull(l.mover, l.glow, l.bar, l.base, l.root).forEach { it.destroy() }
    }
    live.clear()
    for (hs in handState) { hs.ringCyan?.destroy(); hs.ringHot?.destroy(); hs.ringCyan = null; hs.ringHot = null; hs.hover = null }
  }

  // ---- geometry helpers ---------------------------------------------------------------------------

  private fun worldPose(def: ControlDef, mech: Pose, seatLocal: Vector3): Pose =
      Pose(mech.t.add(mech.q * seatLocal.add(def.pos)), mech.q * Quaternion(def.rot.x, def.rot.y, def.rot.z))

  /** Rotates [q] about [pivot] (all in the control's own space). */
  private fun about(pivot: Vector3, q: Quaternion, extra: Vector3 = Vector3(0f, 0f, 0f)): Pose =
      Pose(pivot.sub(q * pivot).add(extra), q)

  /** Where on the control the hand "touches", in control space. */
  private fun centre(t: ControlType) = when (t) {
    ControlType.BUTTON -> Vector3(0f, 0.04f, 0f)
    ControlType.SWITCH -> Vector3(0f, 0.06f, 0f)
    ControlType.LEVER -> Vector3(0f, 0.12f, 0f)
    ControlType.DIAL -> Vector3(0f, 0.04f, 0f)
    ControlType.SLIDER -> Vector3(0f, 0.04f, 0f)
    ControlType.STICK -> Vector3(0f, 0.14f, 0f)
    ControlType.PEDAL -> Vector3(0f, 0.05f, 0f)
    ControlType.SCREEN -> Vector3(0f, 0.02f, 0f)
    ControlType.LAMP -> Vector3(0f, 0.02f, 0f)
  }

  // ---- per-frame update ---------------------------------------------------------------------------

  private class HandState {
    var hover: Live? = null
    var ringCyan: Entity? = null
    var ringHot: Entity? = null
    var lastDetent = 0
  }

  private val handState = arrayOf(HandState(), HandState())

  /** What the hand uses on this control: the fingertip pokes buttons and switches, the palm grabs the rest. */
  private fun pokes(t: ControlType) = t == ControlType.BUTTON || t == ControlType.SWITCH

  /** Rough size of each control, for the hover ring. */
  private fun ringSize(t: ControlType) = when (t) {
    ControlType.BUTTON -> 0.065f; ControlType.SWITCH -> 0.05f; ControlType.LEVER -> 0.065f; ControlType.DIAL -> 0.08f
    ControlType.SLIDER -> 0.055f; ControlType.STICK -> 0.075f; ControlType.PEDAL -> 0.17f; ControlType.SCREEN -> 0.2f; ControlType.LAMP -> 0.05f
  }

  /**
   * [left] / [right] are this frame's controller readings (null if not tracked).
   * [moveMode] turns grip into "carry this control".
   */
  fun update(left: HandReading?, right: HandReading?, mech: Pose, seatLocal: Vector3, moveMode: Boolean) {
    if (!visible || live.isEmpty()) return

    // after a script restart the new runtime knows nothing: tell it where every control currently is
    if (generationSeen != brain.generation) {
      generationSeen = brain.generation
      for (l in live) l.sent.fill(Float.NaN)
    }

    val hands = listOf(left, right)
    for (l in live) { l.wasHeld = l.held; l.held = false; l.poke = 0f }
    near[0] = false; near[1] = false

    for (h in 0..1) {
      val hs = handState[h]
      val r = hands[h]
      if (r == null) { hs.hover = null; continue }
      val isLeft = h == 0
      val trigger = r.isDown(if (isLeft) VrConfig.TRIGGER_LEFT else VrConfig.TRIGGER_RIGHT)
      val trigPressed = r.justPressed(if (isLeft) VrConfig.TRIGGER_LEFT else VrConfig.TRIGGER_RIGHT)
      val gripMask = if (isLeft) VrConfig.GRIP_BUTTON_LEFT else VrConfig.GRIP_BUTTON_RIGHT
      val grip = r.isDown(gripMask)
      val gripPressed = r.justPressed(gripMask)
      val tip = fingertip(r.pose, isLeft)
      val palm = palm(r.pose, isLeft)

      // already holding something with this hand
      val holding = live.firstOrNull { it.grabHand == h }
      if (holding != null) {
        near[h] = true
        hs.hover = holding
        if (!grip) { release(holding, mech, seatLocal); Haptics.release(isLeft) }
        else drag(holding, palm, r.pose, mech, seatLocal, hs, isLeft)
        continue
      }

      // fingertip pushes: buttons sink under the finger, switches flip when flicked
      if (!moveMode) for (l in live) {
        if (!pokes(l.def.type)) continue
        val tl = localHand(l, tip, mech, seatLocal)
        val radial = sqrt(tl.x * tl.x + tl.z * tl.z)
        if (l.def.type == ControlType.BUTTON) {
          val depth = (BUTTON_TOP - tl.y).coerceIn(0f, BUTTON_TRAVEL)
          if (radial < 0.03f && tl.y > BUTTON_TOP - 0.04f && depth > 0f) {
            l.poke = max(l.poke, depth)
            if (depth > BUTTON_TRAVEL * 0.5f) { l.held = true; l.pressHand = h }
          }
        } else {
          val inZone = abs(tl.x) < 0.03f && tl.y > 0.035f && tl.y < 0.10f && abs(tl.z) < 0.045f
          if (inZone && !l.pokeArmed[h] && System.nanoTime() > l.flipAfter) {
            l.on = !l.on
            l.flipAfter = System.nanoTime() + 350_000_000L
            Haptics.clunk(isLeft)
          }
          l.pokeArmed[h] = inZone
        }
      }

      // find what the hand is next to (fingertip for poke controls, palm for the rest)
      var best: Live? = null
      var bestDist = Float.MAX_VALUE
      for (l in live) {
        val usePoke = pokes(l.def.type) && !moveMode
        val p = if (usePoke) tip else palm
        val reach = if (usePoke) POKE_REACH else VrConfig.CONTROL_REACH
        val local = localHand(l, p, mech, seatLocal).sub(centre(l.def.type))
        val dx = if (l.def.type == ControlType.SLIDER) local.x / 1.6f else local.x
        val dist = sqrt(dx * dx + local.y * local.y + local.z * local.z)
        // the palm can also reach poke controls (then the trigger works them)
        val palmDist = if (usePoke) localHand(l, palm, mech, seatLocal).sub(centre(l.def.type)).len() else Float.MAX_VALUE
        val score = min(dist / reach, palmDist / VrConfig.CONTROL_REACH)
        if (score < 1f && score < bestDist) { bestDist = score; best = l }
      }
      if (best !== hs.hover && best != null) Haptics.hover(isLeft)
      hs.hover = best
      val b = best ?: continue
      near[h] = true

      if (moveMode) {
        if (gripPressed) {
          b.grabHand = h
          b.moving = true
          b.moveOffset = origin(b.def, mech, seatLocal).sub(palm)
          Haptics.press(isLeft)
        }
        continue
      }
      when (b.def.type) {
        ControlType.BUTTON -> if (trigger) { b.held = true; b.pressHand = h }
        ControlType.SWITCH -> if (trigPressed) { b.on = !b.on; Haptics.clunk(isLeft) }
        ControlType.LEVER, ControlType.SLIDER, ControlType.DIAL, ControlType.STICK, ControlType.PEDAL ->
          if (gripPressed) { beginGrab(b, h, palm, r.pose, mech, seatLocal); hs.lastDetent = detent(b); Haptics.press(isLeft) }
        else -> {}
      }
    }

    for (l in live) {
      // button: momentary while held, or flip on each new press when latching
      if (l.def.type == ControlType.BUTTON) {
        if (l.held && !l.wasHeld) Haptics.press(l.pressHand == 0)
        if (!l.held && l.wasHeld) Haptics.release(l.pressHand == 0)
        if (l.def.latch) { if (l.held && !l.wasHeld) l.on = !l.on; l.value = if (l.on) 1f else 0f }
        else { l.on = l.held; l.value = if (l.held) 1f else 0f }
      }
      if (l.def.type == ControlType.SWITCH) l.value = if (l.on) 1f else 0f
      // a joystick springs back when let go
      if (l.def.type == ControlType.STICK && l.grabHand < 0) { l.x *= 0.7f; l.y *= 0.7f; if (abs(l.x) < 0.02f) l.x = 0f; if (abs(l.y) < 0.02f) l.y = 0f }
      if (l.def.type == ControlType.PEDAL && l.grabHand < 0) l.value = max(0f, l.value - 0.12f)
      if (l.moving) { /* the root is placed by drag() while carried */ } else l.root.setComponent(Transform(worldPose(l.def, mech, seatLocal)))
      pose(l)
      send(l)
    }
    rings(mech, seatLocal)
  }


  private fun detent(l: Live): Int = when (l.def.type) {
    ControlType.LEVER, ControlType.SLIDER, ControlType.PEDAL -> (l.value * 10f).toInt()
    ControlType.DIAL -> (l.value * 12f).toInt()
    ControlType.STICK -> ((l.x + 1f) * 3f).toInt() * 10 + ((l.y + 1f) * 3f).toInt()
    else -> 0
  }

  /** Cyan ring = this hand can use it; orange = holding it. */
  private fun rings(mech: Pose, seat: Vector3) {
    for (h in 0..1) {
      val hs = handState[h]
      val cyan = hs.ringCyan ?: Entity.create(listOf(Mesh("apk:///prims/torus_glow_cyan.glb".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(Vector3(0f, -100f, 0f))), Scale(Vector3(0.05f, 0.02f, 0.05f)), Visible(false))).also { hs.ringCyan = it }
      val hot = hs.ringHot ?: Entity.create(listOf(Mesh("apk:///prims/torus_glow_hot.glb".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(Vector3(0f, -100f, 0f))), Scale(Vector3(0.05f, 0.02f, 0.05f)), Visible(false))).also { hs.ringHot = it }
      val l = hs.hover
      if (l == null || !live.contains(l)) {
        cyan.setComponent(Visible(false)); hot.setComponent(Visible(false)); continue
      }
      val grabbed = l.grabHand == h || l.held
      val q = mech.q * Quaternion(l.def.rot.x, l.def.rot.y, l.def.rot.z)
      val at = if (l.moving) l.root.getComponent<Transform>().transform.t else origin(l.def, mech, seat)
      // a halo around the part you touch (cap, knob, handle), not the base plate
      val c = at.add(q * centre(l.def.type))
      val sz = ringSize(l.def.type) * if (h == 1 && handState[0].hover === l) 1.12f else 1f
      val show = if (grabbed) hot else cyan
      val hide = if (grabbed) cyan else hot
      show.setComponent(Transform(Pose(c, q)))
      show.setComponent(Scale(Vector3(sz, sz * 0.5f, sz)))
      show.setComponent(Visible(true))
      hide.setComponent(Visible(false))
    }
  }

  private fun origin(d: ControlDef, mech: Pose, seat: Vector3) = mech.t.add(mech.q * seat.add(d.pos))

  private fun axes(d: ControlDef, mech: Pose): Array<Vector3> {
    val q = mech.q * Quaternion(d.rot.x, d.rot.y, d.rot.z)
    return arrayOf(q * Vector3(1f, 0f, 0f), q * Vector3(0f, 1f, 0f), q * Vector3(0f, 0f, 1f))
  }

  /** Hand position in the control's own axes. */
  private fun localHand(l: Live, hand: Vector3, mech: Pose, seat: Vector3): Vector3 {
    val ax = axes(l.def, mech)
    val d = hand.sub(origin(l.def, mech, seat))
    return Vector3(d.dot(ax[0]), d.dot(ax[1]), d.dot(ax[2]))
  }

  /** Wrist twist about the control's up axis, degrees: the controller's right vector projected on the control's plane. */
  private fun twist(l: Live, controller: Pose, mech: Pose): Float {
    val ax = axes(l.def, mech)
    var v = controller.q * Vector3(1f, 0f, 0f)
    if (abs(v.dot(ax[1])) > 0.9f) v = controller.q * Vector3(0f, 0f, 1f) // right vector along the axis: use forward instead
    return Math.toDegrees(atan2(v.dot(ax[0]).toDouble(), v.dot(ax[2]).toDouble())).toFloat()
  }

  private fun beginGrab(l: Live, hand: Int, pos: Vector3, controller: Pose, mech: Pose, seat: Vector3) {
    l.grabHand = hand
    l.moving = false
    l.startValue = l.value
    l.startX = l.x
    l.startY = l.y
    l.startLocal = localHand(l, pos, mech, seat)
    l.startAngle = twist(l, controller, mech)
    if (l.def.type == ControlType.PEDAL) l.startValue = max(l.value, 0.35f)
  }

  private fun drag(l: Live, hand: Vector3, controller: Pose, mech: Pose, seat: Vector3, hs: HandState, isLeft: Boolean) {
    if (l.moving) {
      l.root.setComponent(Transform(Pose(hand.add(l.moveOffset), mech.q * Quaternion(l.def.rot.x, l.def.rot.y, l.def.rot.z))))
      return
    }
    val now = localHand(l, hand, mech, seat)
    val dx = now.x - l.startLocal.x
    val dy = now.y - l.startLocal.y
    val dz = now.z - l.startLocal.z
    when (l.def.type) {
      ControlType.LEVER -> l.value = (l.startValue + dz / 0.20f).coerceIn(0f, 1f)
      ControlType.SLIDER -> l.value = (l.startValue + dx / 0.20f).coerceIn(0f, 1f)
      ControlType.PEDAL -> l.value = (l.startValue + (-dy + dz * 0.5f) / 0.06f).coerceIn(0f, 1f)
      ControlType.DIAL -> {
        val a = twist(l, controller, mech)
        l.value = (l.startValue + wrapDeg(a - l.startAngle) * VrConfig.DIAL_TURN_SIGN / 270f).coerceIn(0f, 1f)
        // keep the reference moving so a long twist can go all the way round in several grabs
        l.startAngle = a
        l.startValue = l.value
      }
      ControlType.STICK -> {
        l.x = (l.startX + dx / 0.12f).coerceIn(-1f, 1f)
        l.y = (l.startY + dz / 0.12f).coerceIn(-1f, 1f)
      }
      else -> {}
    }
    val d = detent(l)
    if (d != hs.lastDetent) { hs.lastDetent = d; Haptics.tick(isLeft) }
  }
  private fun release(l: Live, mech: Pose, seat: Vector3) {
    if (l.moving) {
      // turn where the hand left it back into seat-relative metres, snapped to 1 cm
      val p = l.root.getComponent<Transform>().transform.t
      val d = p.sub(mech.t)
      val mx = mech.q * Vector3(1f, 0f, 0f)
      val my = mech.q * Vector3(0f, 1f, 0f)
      val mz = mech.q * Vector3(0f, 0f, 1f)
      fun snap(v: Float) = Math.round(v * 100f) / 100f
      val rel = Vector3(snap(d.dot(mx) - seat.x), snap(d.dot(my) - seat.y), snap(d.dot(mz) - seat.z))
      l.moving = false
      l.grabHand = -1
      BayState.updateControl(l.def.copy(pos = rel)) // rebuilds the cockpit with the new position
      return
    }
    l.grabHand = -1
  }

  // ---- visuals --------------------------------------------------------------------------------------

  private fun pose(l: Live) {
    val m = l.mover
    when (l.def.type) {
      ControlType.BUTTON -> m?.setComponent(Transform(Pose(Vector3(0f, -max(l.poke, if (l.value > 0.5f) BUTTON_TRAVEL else 0f), 0f))))
      ControlType.SWITCH -> {
        val deg = (if (l.on) 1f else -1f) * 25f * TILT_FWD_SIGN
        m?.setComponent(Transform(about(Vector3(0f, 0.026f, 0f), Quaternion(deg, 0f, 0f))))
      }
      ControlType.LEVER -> {
        val deg = (l.value - 0.5f) * 70f * TILT_FWD_SIGN
        m?.setComponent(Transform(about(Vector3(0f, 0.04f, 0f), Quaternion(deg, 0f, 0f))))
      }
      ControlType.DIAL -> m?.setComponent(Transform(Pose(Vector3(0f, 0f, 0f), Quaternion(0f, (-135f + 270f * l.value) * VrConfig.DIAL_TURN_SIGN, 0f))))
      ControlType.SLIDER -> m?.setComponent(Transform(Pose(Vector3(-0.10f + 0.20f * l.value, 0f, 0f))))
      ControlType.STICK -> {
        val q = Quaternion(l.y * 20f * TILT_FWD_SIGN, 0f, l.x * 20f * TILT_RIGHT_SIGN) // push forward = +y, right = +x
        m?.setComponent(Transform(about(Vector3(0f, 0.045f, 0f), q)))
      }
      ControlType.PEDAL -> {
        val heel = Vector3(0f, 0.03f, 0.09f * VrConfig.GLTF_Z_SIGN)
        m?.setComponent(Transform(about(heel, Quaternion(-l.value * 18f * TILT_FWD_SIGN, 0f, 0f))))
      }
      ControlType.SCREEN -> {
        val v = brain.value(l.def.bind.ifBlank { l.def.id })
        val f = if (l.def.max > 0f) (v / l.def.max).coerceIn(0.01f, 1f) else 0.01f
        l.bar?.setComponent(Transform(Pose(Vector3(-0.085f + 0.085f * f, 0.021f, 0f))))
        l.bar?.setComponent(Scale(Vector3(0.17f * f, 0.004f, 0.02f)))
      }
      ControlType.LAMP -> {
        val v = brain.value(l.def.bind.ifBlank { l.def.id })
        l.glow?.setComponent(Visible(v >= 0.5f))
      }
    }
  }

  /** Sends a control's value to the script when it changes. */
  private fun send(l: Live) {
    when (l.def.type) {
      ControlType.STICK -> {
        sendIf(l, 0, l.def.id, max(abs(l.x), abs(l.y)))
        sendIf(l, 1, "${l.def.id}.x", l.x)
        sendIf(l, 2, "${l.def.id}.y", l.y)
      }
      ControlType.SCREEN, ControlType.LAMP -> {}
      else -> sendIf(l, 0, l.def.id, l.value)
    }
  }

  private fun sendIf(l: Live, slot: Int, name: String, v: Float) {
    if (l.sent[slot] != v) {
      l.sent[slot] = v
      brain.setInput(name, v.toDouble())
    }
  }
}
