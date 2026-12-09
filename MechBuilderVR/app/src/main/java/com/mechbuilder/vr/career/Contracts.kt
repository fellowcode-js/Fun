package com.mechbuilder.vr.career

import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.util.Random

/** What a pilot did in one finished match. [mode] is the Mode enum name, [map] the map id. */
class MatchResult(val kills: Int, val deaths: Int, val won: Boolean, val waves: Int, val mode: String, val map: String)

/** One of the day's three objectives. [gain] says how much a match moves it. */
class Contract(val title: String, val text: String, val goal: Int, val credits: Int, val xp: Int, val gain: (MatchResult) -> Int)

/**
 * Daily contracts: three objectives that change every day (the same three for everyone on a given date).
 * Progress is added up across the day's matches; finishing one pays out at the end of that match.
 */
object Contracts {
  private class Template(val title: String, val goals: IntArray, val credits: (Int) -> Int, val xp: (Int) -> Int,
                         val text: (Int) -> String, val gain: (Int, MatchResult) -> Int)

  private val TEMPLATES = listOf(
      Template("Gunner", intArrayOf(8, 12, 16), { 40 + it * 12 }, { 30 + it * 6 }, { "Score $it kills" }) { _, r -> r.kills },
      Template("Victor", intArrayOf(1, 2, 3), { 90 + it * 70 }, { 60 + it * 40 }, { if (it == 1) "Win a match" else "Win $it matches" }) { _, r -> if (r.won) 1 else 0 },
      Template("Regular", intArrayOf(3, 4, 5), { 50 + it * 25 }, { 30 + it * 15 }, { "Play $it matches" }) { _, _ -> 1 },
      Template("Frontiersman", intArrayOf(2, 3), { 70 + it * 40 }, { 40 + it * 25 }, { "Play $it matches on Frost Rift" }) { _, r -> if (r.map == "frost") 1 else 0 },
      Template("Dune Runner", intArrayOf(2, 3), { 70 + it * 40 }, { 40 + it * 25 }, { "Play $it matches on Dune Basin" }) { _, r -> if (r.map == "desert") 1 else 0 },
      Template("Last Stand", intArrayOf(3, 5, 7), { 60 + it * 40 }, { 40 + it * 25 }, { "Clear $it survival waves" }) { _, r -> if (r.mode == "SURVIVAL") r.waves else 0 },
      Template("Clean Sweep", intArrayOf(1), { 260 }, { 160 }, { "Win a match without being destroyed" }) { _, r -> if (r.won && r.deaths == 0) 1 else 0 },
      Template("Brawler", intArrayOf(5, 7, 9), { 50 + it * 22 }, { 40 + it * 14 }, { "Get $it kills in a single match" }) { g, r -> if (r.kills >= g) 1 else 0 },
  )

  /** The three contracts for a day (days since 1970-01-01). Pure: the same day always gives the same contracts. */
  fun forDay(epochDay: Long): List<Contract> {
    val rng = Random(epochDay * 7919L + 13)
    val order = TEMPLATES.indices.shuffled(kotlin.random.Random(rng.nextLong())).take(3)
    return order.map { i ->
      val t = TEMPLATES[i]
      val goal = t.goals[rng.nextInt(t.goals.size)]
      Contract(t.title, t.text(goal), goal, t.credits(goal), t.xp(goal)) { r -> t.gain(goal, r) }
    }
  }

  var day by mutableStateOf(-1L)
    private set
  var contracts by mutableStateOf(listOf<Contract>())
    private set
  var progress by mutableStateOf(listOf(0, 0, 0))
    private set
  var done by mutableStateOf(listOf(false, false, false))
    private set

  private var prefs: SharedPreferences? = null

  fun init(p: SharedPreferences, today: Long) {
    prefs = p
    val saved = p.getLong("ct_day", -1L)
    if (saved == today) {
      progress = List(3) { p.getInt("ct_p$it", 0) }
      done = List(3) { p.getBoolean("ct_d$it", false) }
    } else {
      progress = listOf(0, 0, 0); done = listOf(false, false, false)
    }
    roll(today)
  }

  /** Switches to [today]'s contracts, resetting progress when the date changed. */
  fun roll(today: Long) {
    if (today == day) return
    if (day != -1L) { progress = listOf(0, 0, 0); done = listOf(false, false, false) }
    day = today
    contracts = forDay(today)
    save()
  }

  class Completed(val title: String, val credits: Int, val xp: Int)

  /** Adds a finished match to today's progress; returns the contracts it completed. */
  fun record(r: MatchResult, today: Long): List<Completed> {
    roll(today)
    val p = progress.toMutableList(); val d = done.toMutableList()
    val out = ArrayList<Completed>()
    for (i in 0 until 3) {
      if (d[i]) continue
      val c = contracts[i]
      p[i] = (p[i] + c.gain(r)).coerceAtMost(c.goal)
      if (p[i] >= c.goal) { d[i] = true; out += Completed(c.title, c.credits, c.xp) }
    }
    progress = p; done = d
    save()
    return out
  }

  internal fun resetForTests() { day = -1L; progress = listOf(0, 0, 0); done = listOf(false, false, false); contracts = emptyList() }

  private fun save() {
    prefs?.edit()?.apply {
      putLong("ct_day", day)
      for (i in 0 until 3) { putInt("ct_p$i", progress[i]); putBoolean("ct_d$i", done[i]) }
    }?.apply()
  }
}

/** Lifetime medals. Each pays once. [test] sees the lifetime totals and the match that just ended (null when checked after a purchase). */
class Medal(val id: String, val name: String, val hint: String, val credits: Int, val test: (Stats, MatchResult?) -> Boolean)

/** Lifetime totals the medals look at. */
class Stats(val matches: Int, val wins: Int, val kills: Int, val rank: Int, val partsBought: Int)

object Medals {
  val ALL = listOf(
      Medal("first_blood", "First Blood", "Destroy an enemy mech", 50) { s, _ -> s.kills >= 1 },
      Medal("victor", "Victor", "Win a match", 100) { s, _ -> s.wins >= 1 },
      Medal("unbroken", "Unbroken", "Win without being destroyed", 200) { _, r -> r != null && r.won && r.deaths == 0 },
      Medal("overkill", "Overkill", "10 kills in one match", 250) { _, r -> r != null && r.kills >= 10 },
      Medal("frostbite", "Frostbite", "Win on Frost Rift", 150) { _, r -> r != null && r.won && r.map == "frost" },
      Medal("dune_king", "Dune King", "Win on Dune Basin", 150) { _, r -> r != null && r.won && r.map == "desert" },
      Medal("survivor", "Survivor", "Clear 5 survival waves", 200) { _, r -> r != null && r.mode == "SURVIVAL" && r.waves >= 5 },
      Medal("centurion", "Centurion", "100 lifetime kills", 400) { s, _ -> s.kills >= 100 },
      Medal("regular", "Regular", "Play 25 matches", 250) { s, _ -> s.matches >= 25 },
      Medal("shopper", "Shopper", "Buy 5 parts", 120) { s, _ -> s.partsBought >= 5 },
      Medal("collector", "Collector", "Buy 20 parts", 500) { s, _ -> s.partsBought >= 20 },
      Medal("veteran", "Veteran", "Reach rank Veteran", 300) { s, _ -> s.rank >= 2 },
      Medal("legend", "Legend", "Reach rank Legend", 1000) { s, _ -> s.rank >= 5 },
  )

  var earned by mutableStateOf(setOf<String>())
    private set
  private var prefs: SharedPreferences? = null

  internal fun resetForTests() { earned = emptySet() }

  fun init(p: SharedPreferences) { prefs = p; earned = p.getStringSet("medals", emptySet())?.toSet() ?: emptySet() }

  /** Medals newly earned by these totals (and match), recorded as earned. */
  fun check(stats: Stats, result: MatchResult?): List<Medal> {
    val fresh = ALL.filter { it.id !in earned && it.test(stats, result) }
    if (fresh.isNotEmpty()) {
      earned = earned + fresh.map { it.id }
      prefs?.edit()?.putStringSet("medals", earned)?.apply()
    }
    return fresh
  }
}
