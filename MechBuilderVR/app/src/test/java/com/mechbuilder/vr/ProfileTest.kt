package com.mechbuilder.vr

import com.mechbuilder.vr.career.Profile
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ProfileTest {
  @org.junit.Before fun fresh() = Profile.resetForTests()

  @Test fun starterKitIsFreeAndOthersCost() {
    assertTrue(Profile.isOwned("torso_frame"))
    assertTrue(Profile.isOwned("wpn_autocannon"))
    assertFalse(Profile.isOwned("wpn_railgun"))
    assertEquals(0, Profile.price("legs_biped"))
    assertEquals(1200, Profile.price("wpn_lance"))
  }

  @Test fun heavyHardwareNeedsRank() {
    assertEquals(0, Profile.rankNeeded("torso_scout"))
    assertEquals(1, Profile.rankNeeded("legs_heavy"))
    assertEquals(2, Profile.rankNeeded("torso_fortress"))
    assertEquals(3, Profile.rankNeeded("wpn_railgun"))
  }

  @Test fun ranksFollowXp() {
    assertEquals(0, Profile.rankIndexFor(0))
    assertEquals(1, Profile.rankIndexFor(300))
    assertEquals(2, Profile.rankIndexFor(1200))
    assertEquals(5, Profile.rankIndexFor(99999))
  }

  @Test fun winsPayMoreThanLosses() {
    val loss = Profile.reward(3, false, 0)
    val win = Profile.reward(3, true, 0)
    assertTrue(win.first > loss.first && win.second > loss.second)
    assertEquals(50 + 3 * 30, loss.first)
    // survival pays per wave
    assertTrue(Profile.reward(0, false, 5).first > Profile.reward(0, false, 1).first)
  }

  @Test fun buyingNeedsCreditsAndRank() {
    // fresh profile: 400 credits, Cadet. A tier-1 part (150) is affordable, a tier-2 part needs rank Pilot.
    assertTrue(Profile.canBuy("torso_scout"))
    assertFalse(Profile.canBuy("legs_heavy"))
    val msg = Profile.buy("legs_heavy")
    assertTrue(msg, msg.contains("rank"))
    assertFalse(Profile.isOwned("legs_heavy"))
  }
}
