package com.mechbuilder.vr

import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.sqrt

// Small vector helpers. They use plain names (add/sub/mulf/...) so they never clash with operators the SDK may or may not have.

fun Vector3.add(o: Vector3) = Vector3(x + o.x, y + o.y, z + o.z)
fun Vector3.sub(o: Vector3) = Vector3(x - o.x, y - o.y, z - o.z)
fun Vector3.mulf(k: Float) = Vector3(x * k, y * k, z * k)
fun Vector3.dot(o: Vector3) = x * o.x + y * o.y + z * o.z
fun Vector3.len() = sqrt(x * x + y * y + z * z)
fun Vector3.norm(): Vector3 { val l = len(); return if (l < 1e-6f) Vector3(0f, 0f, 0f) else Vector3(x / l, y / l, z / l) }
fun Vector3.lerpTo(o: Vector3, t: Float) = Vector3(x + (o.x - x) * t, y + (o.y - y) * t, z + (o.z - z) * t)
fun Vector3.dist(o: Vector3) = sub(o).len()

val ZERO3 get() = Vector3(0f, 0f, 0f)
val IDENTITY get() = Quaternion(0f, 0f, 0f)

/**
 * Rotation that takes a limb hanging straight down (-Y, how the pilot's arm models are authored)
 * to point along [dir]. Built from a pitch and a yaw whose signs are checked numerically, so it does
 * not depend on which handedness / Euler order the SDK uses.
 */
fun aimDown(dir: Vector3): Quaternion {
  val l = dir.len()
  if (l < 1e-4f) return IDENTITY
  val dx = dir.x / l
  val dy = dir.y / l
  val dz = dir.z / l
  val h = hypot(dx, dz)
  val theta = Math.toDegrees(atan2(h.toDouble(), (-dy).toDouble())).toFloat()
  val down = Vector3(0f, -1f, 0f)
  val qa = Quaternion(theta, 0f, 0f)
  val qb = Quaternion(-theta, 0f, 0f)
  val pitch = if ((qa * down).z >= (qb * down).z) qa else qb // the one that tips the limb toward +Z
  val yaw = if (h > 1e-4f) yawFacing(dx, dz) else IDENTITY
  return yaw * pitch
}

/** Wraps an angle in degrees to -180..180. */
fun wrapDeg(a: Float): Float {
  var v = a % 360f
  if (v > 180f) v -= 360f
  if (v < -180f) v += 360f
  return v
}

/** Rotation that turns forward (+Z) toward [dir]. The pitch sign is checked numerically, like [aimDown]. */
fun lookAlong(dir: Vector3): Quaternion {
  val l = dir.len()
  if (l < 1e-4f) return IDENTITY
  val dx = dir.x / l
  val dy = dir.y / l
  val dz = dir.z / l
  val h = hypot(dx, dz)
  val theta = Math.toDegrees(atan2(kotlin.math.abs(dy).toDouble(), h.toDouble())).toFloat()
  val fwd = Vector3(0f, 0f, 1f)
  val qa = Quaternion(theta, 0f, 0f)
  val qb = Quaternion(-theta, 0f, 0f)
  val raises = if ((qa * fwd).y >= (qb * fwd).y) qa else qb // the pitch that lifts the nose
  val lowers = if (raises === qa) qb else qa
  val pitch = if (dy >= 0f) raises else lowers
  val yaw = if (h > 1e-4f) yawFacing(dx, dz) else IDENTITY
  return yaw * pitch
}

/** +1 when a positive pitch in Quaternion(pitch, yaw, roll) tips an upright (+Y) object toward +Z (forward), else -1. */
val TILT_FWD_SIGN: Float by lazy { if ((Quaternion(30f, 0f, 0f) * Vector3(0f, 1f, 0f)).z > 0f) 1f else -1f }

/** +1 when a positive roll tips an upright object toward +X (right), else -1. */
val TILT_RIGHT_SIGN: Float by lazy { if ((Quaternion(0f, 0f, 30f) * Vector3(0f, 1f, 0f)).x > 0f) 1f else -1f }

/** Orientation whose forward is [fwd] and whose up is as close to [up] as possible. Used to rebuild a pose sent over the network. */
fun orientFrom(fwd: Vector3, up: Vector3): Quaternion {
  val f = fwd.norm()
  if (f.len() < 1e-4f) return IDENTITY
  val base = lookAlong(f)
  val up0 = base * Vector3(0f, 1f, 0f)
  val u = up.norm()
  val cross = Vector3(up0.y * u.z - up0.z * u.y, up0.z * u.x - up0.x * u.z, up0.x * u.y - up0.y * u.x)
  val deg = Math.toDegrees(atan2(cross.dot(f).toDouble(), up0.dot(u).toDouble())).toFloat()
  // the sign of a roll depends on the SDK's conventions, so try both and keep the one that lands on [up]
  val qa = base * Quaternion(0f, 0f, deg)
  val qb = base * Quaternion(0f, 0f, -deg)
  val ua = (qa * Vector3(0f, 1f, 0f)).dot(u)
  val ub = (qb * Vector3(0f, 1f, 0f)).dot(u)
  return if (ua >= ub) qa else qb
}
