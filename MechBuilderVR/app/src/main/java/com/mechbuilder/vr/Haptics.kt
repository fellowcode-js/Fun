package com.mechbuilder.vr

import com.meta.spatial.core.Hand
import com.meta.spatial.core.SpatialInterface

/** Controller rumble. Set up by [MechVrActivity] once the scene exists; silent before that. */
object Haptics {
  @Volatile var spatial: SpatialInterface? = null

  /** [amp] 0..1, [ms] duration. */
  fun pulse(left: Boolean, amp: Float, ms: Int, freq: Float = 200f) {
    val s = spatial ?: return
    runCatching { s.applyHapticFeedback(if (left) Hand.LEFT else Hand.RIGHT, amp.coerceIn(0f, 1f), ms * 1_000_000L, freq) }
  }

  fun tick(left: Boolean) = pulse(left, 0.12f, 8)
  fun hover(left: Boolean) = pulse(left, 0.08f, 10)
  fun press(left: Boolean) = pulse(left, 0.45f, 22)
  fun release(left: Boolean) = pulse(left, 0.2f, 12)
  fun clunk(left: Boolean) = pulse(left, 0.7f, 30, 120f)
}
