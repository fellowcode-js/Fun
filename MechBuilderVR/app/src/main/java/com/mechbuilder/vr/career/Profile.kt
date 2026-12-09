package com.mechbuilder.vr.career

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.PartCatalog
import com.mechbuilder.vr.mech.PartDef

/**
 * The pilot's career: credits and XP earned in matches, a rank, lifetime stats, and which mech parts
 * are unlocked. Saved on the headset. A starter kit is free; everything else costs credits, and the
 * heavier hardware also needs a rank. Parts you build yourself (Workshop, Weapon Malyu) are always free.
 */
object Profile {
  class Rank(val name: String, val xp: Int)

  val RANKS = listOf(Rank("Cadet", 0), Rank("Pilot", 600), Rank("Veteran", 2000), Rank("Ace", 5000), Rank("Warlord", 10000), Rank("Legend", 18000))
  private val PRICE = intArrayOf(0, 150, 350, 700, 1200)
  private val RANK_NEEDED = intArrayOf(0, 0, 1, 2, 3)
  const val START_CREDITS = 400

  /** part id -> tier (0 = starter kit, free). Unlisted parts count as tier 1. */
  private val TIERS: Map<String, Int> = buildMap {
    listOf("torso_frame", "legs_biped", "arm_std", "head_visor", "sh_plate", "back_thrust", "wpn_autocannon", "wpn_missile", "acc_antenna",
        "head_dome", "arm_light", "back_battery", "acc_lightbar", "acc_plate", "back_radiator").forEach { put(it, 0) }
    listOf("torso_scout", "torso_raider", "legs_strider", "arm_heavy", "head_twin", "head_cyclops", "sh_spike", "sh_cannon", "back_wings", "back_cargo",
        "acc_searchlight", "acc_sensor", "acc_smoke", "acc_ammo", "acc_banner", "wpn_scatter", "wpn_flamer", "wpn_blade", "wpn_shield", "sh_pod").forEach { put(it, 1) }
    listOf("torso_hauler", "legs_heavy", "legs_hover", "arm_claw", "head_radar", "head_bubble", "sh_shield", "sh_rack", "back_rockets", "back_mines",
        "acc_dish", "acc_gunpod", "wpn_gatling", "wpn_laser", "wpn_grenade", "wpn_tesla").forEach { put(it, 2) }
    listOf("torso_fortress", "legs_tracks", "legs_quad", "arm_piston", "head_antler", "sh_disc", "sh_swarm", "back_artillery", "acc_shieldgen",
        "wpn_plasma", "wpn_flak", "wpn_piledriver").forEach { put(it, 3) }
    listOf("wpn_railgun", "wpn_lance").forEach { put(it, 4) }
  }

  private var prefs: android.content.SharedPreferences? = null

  var credits by mutableIntStateOf(START_CREDITS)
    private set
  var xp by mutableIntStateOf(0)
    private set
  var matches by mutableIntStateOf(0)
    private set
  var wins by mutableIntStateOf(0)
    private set
  var kills by mutableIntStateOf(0)
    private set
  var deaths by mutableIntStateOf(0)
    private set
  var owned by mutableStateOf(setOf<String>())
    private set

  fun init(ctx: Context) {
    val p = ctx.getSharedPreferences("mechvr_career", Context.MODE_PRIVATE)
    prefs = p
    credits = p.getInt("credits", START_CREDITS)
    xp = p.getInt("xp", 0)
    matches = p.getInt("matches", 0); wins = p.getInt("wins", 0); kills = p.getInt("kills", 0); deaths = p.getInt("deaths", 0)
    owned = p.getStringSet("owned", emptySet())?.toSet() ?: emptySet()
    Contracts.init(p, today())
    Medals.init(p)
  }

  /** Days since 1970-01-01 on the headset's clock; the contracts change when this does. */
  fun today(): Long = java.time.LocalDate.now().toEpochDay()

  private fun stats() = Stats(matches, wins, kills, rankIndex, owned.size)

  /** Pays out medals earned by the current totals (and the match that just ended, if any). Returns report lines. */
  private fun payMedals(result: MatchResult?): List<String> =
      Medals.check(stats(), result).map { credits += it.credits; "MEDAL   ${it.name}   +${it.credits} credits" }

  /** Back to a brand-new pilot (unit tests share this global state). */
  internal fun resetForTests() {
    credits = START_CREDITS; xp = 0; matches = 0; wins = 0; kills = 0; deaths = 0; owned = emptySet()
    Contracts.resetForTests(); Medals.resetForTests()
  }

  private fun save() {
    prefs?.edit()?.putInt("credits", credits)?.putInt("xp", xp)?.putInt("matches", matches)?.putInt("wins", wins)
        ?.putInt("kills", kills)?.putInt("deaths", deaths)?.putStringSet("owned", owned)?.apply()
  }

  // ---- ranks --------------------------------------------------------------------------------------
  fun rankIndexFor(xp: Int) = RANKS.indexOfLast { xp >= it.xp }.coerceAtLeast(0)
  val rankIndex get() = rankIndexFor(xp)
  val rankName get() = RANKS[rankIndex].name
  /** 0..1 progress to the next rank (1 at the top rank). */
  val rankProgress: Float get() {
    val i = rankIndex
    if (i >= RANKS.lastIndex) return 1f
    return ((xp - RANKS[i].xp).toFloat() / (RANKS[i + 1].xp - RANKS[i].xp)).coerceIn(0f, 1f)
  }
  val nextRankXp get() = RANKS.getOrNull(rankIndex + 1)?.xp

  // ---- parts --------------------------------------------------------------------------------------
  fun tier(id: String) = TIERS[id] ?: 1
  fun price(id: String) = PRICE[tier(id)]
  fun rankNeeded(id: String) = RANK_NEEDED[tier(id)]
  private fun isCustom(id: String) = PartCatalog[id]?.isCustom == true

  fun isOwned(id: String) = tier(id) == 0 || id in owned || isCustom(id)
  fun rankOk(id: String) = rankIndex >= rankNeeded(id)
  fun canBuy(id: String) = !isOwned(id) && rankOk(id) && credits >= price(id)

  /** Tries to buy a part; returns a message for the bay's toast. */
  fun buy(id: String): String {
    val name = PartCatalog[id]?.name ?: id
    return when {
      isOwned(id) -> "You already own $name."
      !rankOk(id) -> "$name needs rank ${RANKS[rankNeeded(id)].name}."
      credits < price(id) -> "$name costs ${price(id)} credits; you have $credits."
      else -> {
        credits -= price(id)
        owned = owned + id
        val medals = payMedals(null)
        save()
        "Bought $name for ${price(id)} credits." + medals.joinToString("") { " ${it.substringBefore("   +")}!" }
      }
    }
  }

  fun lockedIn(bp: MechBlueprint): List<PartDef> =
      bp.parts.values.toSet().mapNotNull { id -> PartCatalog[id]?.takeIf { !isOwned(it.id) } }

  fun deployable(bp: MechBlueprint) = lockedIn(bp).isEmpty()

  // ---- match rewards --------------------------------------------------------------------------------
  class Payout(val credits: Int, val xp: Int, val rankedUpTo: String?, val extra: List<String> = emptyList()) {
    fun lines(): List<String> = buildList {
      add("REWARD   +$credits credits    +$xp XP")
      addAll(extra)
      if (rankedUpTo != null) add("RANK UP!   You are now a $rankedUpTo")
    }
  }

  /** Reward for a finished match. [wavesCleared] is for Survival, [won] is a win for your side. */
  fun reward(kills: Int, won: Boolean, wavesCleared: Int): Pair<Int, Int> =
      (50 + kills * 30 + (if (won) 200 else 0) + wavesCleared * 40) to (30 + kills * 20 + (if (won) 120 else 0) + wavesCleared * 25)

  fun award(killCount: Int, deathCount: Int, won: Boolean, wavesCleared: Int = 0, mode: String = "", map: String = "", day: Long = today()): Payout {
    val (c, x) = reward(killCount, won, wavesCleared)
    val before = rankIndex
    credits += c; xp += x
    matches++; if (won) wins++
    kills += killCount; deaths += deathCount
    val result = MatchResult(killCount, deathCount, won, wavesCleared, mode, map)
    val extra = ArrayList<String>()
    var bonusC = c; var bonusX = x
    for (done in Contracts.record(result, day)) {
      credits += done.credits; xp += done.xp
      bonusC += done.credits; bonusX += done.xp
      extra += "CONTRACT   ${done.title}   +${done.credits} credits  +${done.xp} XP"
    }
    extra += payMedals(result)
    save()
    return Payout(bonusC, bonusX, if (rankIndex > before) rankName else null, extra)
  }
}
