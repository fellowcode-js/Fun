package com.mechbuilder.vr

import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.career.Profile
import com.mechbuilder.vr.combat.BotPresets
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.PartCatalog
import com.mechbuilder.vr.mech.Slot
import com.mechbuilder.vr.mech.StatCalc
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** The real part data, loaded the way the game loads it. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class CatalogTest {
  @Before fun load() = PartCatalog.load(ApplicationProvider.getApplicationContext())

  @Test fun theDefaultMechIsBuildableAndOwned() {
    val bp = MechBlueprint()
    val st = StatCalc.compute(bp)
    assertTrue("default mech problems: ${st.problems}", st.deployable)
    assertTrue("default mech must only use free parts: ${Profile.lockedIn(bp).map { it.id }}", Profile.deployable(bp))
  }

  @Test fun everyBotPresetIsBuildable() {
    for (preset in BotPresets.ALL) {
      val st = StatCalc.compute(preset.bp)
      assertTrue("${preset.name}: ${st.problems}", st.deployable)
    }
  }

  @Test fun blueprintsSurviveAJsonRoundTrip() {
    for (preset in BotPresets.ALL) {
      val back = MechBlueprint.fromJson(preset.bp.toJson())
      assertEquals(preset.bp.parts, back.parts)
      assertEquals(preset.bp.paint, back.paint)
    }
  }

  @Test fun everyPartFitsItsSlotsAndComputes() {
    for (p in PartCatalog.all) {
      val slots = Slot.values().filter { it.category == p.category }
      assertTrue("${p.id} has no slot", slots.isNotEmpty())
      for (slot in slots) {
        // swapping any part into a default mech must never throw
        StatCalc.compute(MechBlueprint().with(slot, p.id))
      }
    }
  }

  @Test fun everyPartHasAPriceTier() {
    for (p in PartCatalog.all) if (!p.isCustom) assertTrue("${p.id} price", Profile.price(p.id) in 0..1200)
  }
}
