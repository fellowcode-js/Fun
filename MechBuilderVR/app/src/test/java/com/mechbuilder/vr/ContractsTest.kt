package com.mechbuilder.vr

import com.mechbuilder.vr.career.Contracts
import com.mechbuilder.vr.career.MatchResult
import com.mechbuilder.vr.career.Medals
import com.mechbuilder.vr.career.Profile
import com.mechbuilder.vr.career.Stats
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ContractsTest {
  @org.junit.Before fun fresh() = Profile.resetForTests()

  private fun r(kills: Int = 0, deaths: Int = 1, won: Boolean = false, waves: Int = 0, mode: String = "DEATHMATCH", map: String = "desert") =
      MatchResult(kills, deaths, won, waves, mode, map)

  @Test fun theSameDayAlwaysGivesTheSameThreeDistinctContracts() {
    for (day in 20_000L..20_060L) {
      val a = Contracts.forDay(day); val b = Contracts.forDay(day)
      assertEquals(3, a.size)
      assertEquals(a.map { it.title }, b.map { it.title })
      assertEquals(3, a.map { it.title }.toSet().size)
      assertTrue(a.all { it.goal >= 1 && it.credits > 0 && it.xp > 0 })
    }
    assertTrue("days differ", (20_000L..20_030L).map { d -> Contracts.forDay(d).map { it.title } }.toSet().size > 5)
  }

  @Test fun progressAddsUpAndPaysOnceAndResetsNextDay() {
    Contracts.roll(30_000L)
    val c = Contracts.contracts
    // play enough varied matches to finish whatever today's contracts are
    var paid = 0
    repeat(12) {
      paid += Contracts.record(r(kills = 20, deaths = 0, won = true, waves = 9, mode = "SURVIVAL", map = if (it % 2 == 0) "frost" else "desert"), 30_000L).size
    }
    assertEquals("each contract completes exactly once", 3, paid)
    assertTrue(Contracts.done.all { it })
    Contracts.roll(30_001L)
    assertFalse("a new day starts fresh", Contracts.done.any { it })
    assertEquals(listOf(0, 0, 0), Contracts.progress)
    assertEquals(3, c.size)
  }

  @Test fun medalsPayOnce() {
    val none = Stats(0, 0, 0, 0, 0)
    val first = Medals.check(Stats(1, 0, 1, 0, 0), null).map { it.id }
    assertTrue("first_blood" in first)
    assertTrue(Medals.check(Stats(1, 0, 1, 0, 0), null).isEmpty())
    val perfect = Medals.check(none, r(kills = 10, deaths = 0, won = true, map = "frost")).map { it.id }.toSet()
    assertTrue(setOf("unbroken", "overkill", "frostbite").all { it in perfect })
  }

  @Test fun awardAddsContractAndMedalBonusesToTheReport() {
    val before = Profile.credits
    val p = Profile.award(12, 0, true, 0, "DEATHMATCH", "frost", day = 40_000L)
    assertTrue(p.lines().first().startsWith("REWARD"))
    assertTrue("credits go up by at least the report total", Profile.credits - before >= p.credits)
    assertTrue("medals were listed", p.lines().any { it.startsWith("MEDAL") })
  }
}
