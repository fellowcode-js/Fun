package com.mechbuilder.vr

import com.meta.spatial.core.Hand
import com.meta.spatial.core.SpatialInterface

/** Controller rumble. Set up by [MechVrActivity] once the scene exists; silent before that. */
object Haptics {
  @Volatile var spatial: SpatialInterface? = null

  /** [amp] 0..1, [ms] duration. */
  fun pulse(left: Boolean, amp: Float, ms: Int, freq: Float = 200f) {
    val s = spatial ?: return
    val scale = when (Settings.haptics) { 0 -> return; 1 -> 0.5f; else -> 1f }
    runCatching { s.applyHapticFeedback(if (left) Hand.LEFT else Hand.RIGHT, (amp * scale).coerceIn(0f, 1f), ms * 1_000_000L, freq) }
  }

  /** Kick of a weapon firing: the matching hand (shoulder and back weapons shake both). */
  fun recoil(slot: com.mechbuilder.vr.mech.Slot, damage: Float) {
    val amp = (0.2f + damage / 160f).coerceIn(0.2f, 1f)
    val ms = (14 + damage / 4f).toInt().coerceIn(14, 55)
    when (slot) {
      com.mechbuilder.vr.mech.Slot.WEAPON_L, com.mechbuilder.vr.mech.Slot.SHOULDER_L -> pulse(true, amp, ms, 140f)
      com.mechbuilder.vr.mech.Slot.WEAPON_R, com.mechbuilder.vr.mech.Slot.SHOULDER_R -> pulse(false, amp, ms, 140f)
      else -> { pulse(true, amp * 0.7f, ms, 90f); pulse(false, amp * 0.7f, ms, 90f) }
    }
  }

  fun tick(left: Boolean) = pulse(left, 0.12f, 8)
  fun hover(left: Boolean) = pulse(left, 0.08f, 10)
  fun press(left: Boolean) = pulse(left, 0.45f, 22)
  fun release(left: Boolean) = pulse(left, 0.2f, 12)
  fun clunk(left: Boolean) = pulse(left, 0.7f, 30, 120f)
}
