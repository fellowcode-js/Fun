package com.mechbuilder.vr

import com.meta.spatial.core.Pose
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.Scene

/** Where the player's play space sits in the world. Feet height is 0 on a flat floor. */
class PlayerRig {
  var x = 0f
  var y = 0f
  var z = 0f
  var yawDegrees = 0f
  /** True while the player is strapped into a cockpit: no walking, no snap turn. */
  var locked = false

  /** Walkable area: a circle of [limitRadius] around the origin, or a rectangle (minX, maxX, minZ, maxZ) if [limitBox] is set. */
  var limitRadius = VrConfig.ARENA_RADIUS
  var limitBox: FloatArray? = null

  fun constrain() {
    val b = limitBox
    if (b != null) {
      x = x.coerceIn(b[0], b[1])
      z = z.coerceIn(b[2], b[3])
    } else {
      val r = kotlin.math.sqrt(x * x + z * z)
      if (r > limitRadius - 1f) {
        val s = (limitRadius - 1f) / r
        x *= s
        z *= s
      }
    }
  }

  fun apply(scene: Scene) = scene.setViewOrigin(x, y, z, yawDegrees)
}

/**
 * Left stick = walk (relative to where your head faces), right stick = snap turn.
 * Replaces the SDK's built-in teleport locomotion (unregistered in [MechVrActivity]).
 */
class MechLocomotionSystem(private val rig: PlayerRig) : SystemBase() {
  private var lastNs = 0L
  private var vx = 0f
  private var vz = 0f
  private var turnLatched = false
  // setViewOrigin turns about the play-space centre, not the head. After a snap we measure where the
  // head ended up and slide the rig back so the turn happens in place (no sideways swing).
  private var pivotX = 0f
  private var pivotZ = 0f
  private var pivotFrames = 0

  override fun execute() {
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceAtMost(0.05f)
    lastNs = now
    RigMotion.reset() // first system of the frame: start a fresh record of play-space moves
    if (dt <= 0f) return
    if (rig.locked) {
      vx = 0f
      vz = 0f
      pivotFrames = 0
      return
    }

    if (pivotFrames > 0) {
      pivotFrames--
      val h = getScene().getViewerPose().t
      val dx = pivotX - h.x
      val dz = pivotZ - h.z
      // the new origin can take a frame to show up in the viewer pose; correct once it does
      if (dx * dx + dz * dz > 0.0025f && dx * dx + dz * dz < 25f) {
        rig.x += dx
        rig.z += dz
        rig.constrain()
        rig.apply(getScene())
        pivotFrames = 0
      }
    }

    val body = Body.avatar()
    val left = body?.let { Body.read(it, left = true) }
    val right = body?.let { Body.read(it, left = false) }
    var changed = false

    // ---- snap turn: one step per flick, re-arms when the stick comes back to centre ----------
    val turn = Sticks.turn(right)
    if (turn == 0f) {
      turnLatched = false
    } else if (!turnLatched) {
      turnLatched = true
      val h = getScene().getViewerPose().t
      pivotX = h.x
      pivotZ = h.z
      pivotFrames = 3
      rig.yawDegrees += turn * Settings.snapTurnDeg * VrConfig.TURN_SIGN
      Comfort.turn = 1f
      changed = true
    }

    // ---- walking ------------------------------------------------------------------------------
    val (sx, sy) = Sticks.move(left)
    val head = getScene().getViewerPose()
    val fwd = head.q * Vector3.Forward
    val flatLen = fwd.horizontalLength()
    // looking straight up or down: no usable heading, keep the current velocity decaying
    val fx = if (flatLen > 0.05f) fwd.x / flatLen else 0f
    val fz = if (flatLen > 0.05f) fwd.z / flatLen else 0f
    // left-handed: right = up x forward
    val rx = fz
    val rz = -fx

    val targetX = (rx * sx + fx * sy) * VrConfig.WALK_SPEED
    val targetZ = (rz * sx + fz * sy) * VrConfig.WALK_SPEED
    val k = (VrConfig.ACCELERATION * dt).coerceAtMost(1f)
    vx += (targetX - vx) * k
    vz += (targetZ - vz) * k
    if (sx == 0f && sy == 0f && vx * vx + vz * vz < 0.0004f) {
      vx = 0f
      vz = 0f
    }

    if (vx != 0f || vz != 0f) {
      val ox = rig.x; val oz = rig.z
      rig.x += vx * dt
      rig.z += vz * dt
      pivotX += vx * dt // walking during a pending pivot fix is not undone by it
      pivotZ += vz * dt
      rig.constrain() // stay inside the hangar or the map; real collision comes later
      RigMotion.moved(Pose(Vector3(rig.x - ox, 0f, rig.z - oz)))
      changed = true
    }

    Comfort.walk = (kotlin.math.sqrt(vx * vx + vz * vz) / VrConfig.WALK_SPEED).coerceIn(0f, 1f)
    if (changed) rig.apply(getScene())
  }
}
