package com.mechbuilder.vr.game

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.util.concurrent.ConcurrentLinkedQueue

enum class Stage { MENU, LOBBY, MATCH }

/** What a match is about. */
/** Pages of the main menu's middle column. */
enum class MenuPage { LOBBY, SETTINGS, CAREER }

enum class Mode(val label: String, val blurb: String, val pvp: Boolean = true) {
  DEATHMATCH("Deathmatch", "Every pilot for themselves. First to the kill limit, or most kills when time runs out."),
  TEAM("Team Battle", "Red against Blue, bots fill the teams. First team to 25 kills wins."),
  KOTH("King of the Hill", "Hold the outpost pad alone to score. First to 100 points wins."),
  SURVIVAL("Survival", "Pilots team up against endless waves of bots. 3 lives each. How far can you get?", pvp = false),
}

/** Team ids used in Team Battle. */
object TeamIds { const val RED = 101; const val BLUE = 102 }

/** One row of the roster. Colours are 0xAARRGGBB. */
data class PlayerInfo(
    val id: Int,
    val name: String,
    val ready: Boolean,
    val mech: String,
    val host: Boolean,
    val primary: Int = 0xFFF87010.toInt(),
    val secondary: Int = 0xFF333B47.toInt(),
    val accent: Int = 0xFFFACC1A.toInt(),
)

/** A game found on the local network. */
data class ServerInfo(val name: String, val address: String, val port: Int, val players: Int, val max: Int, val map: String, val state: String) {
  val key get() = "$address:$port"
}

/** Kills and deaths of one pilot or bot in the current match. */
data class Score(val name: String, val kills: Int, val deaths: Int, val bot: Boolean = false)

/** Buttons on the menu and the terminal post these; [GameSystem] carries them out on the main thread. */
sealed class Command {
  object Solo : Command()
  object Host : Command()
  data class Join(val address: String, val port: Int) : Command()
  object Leave : Command()
  object ToggleReady : Command()
  object StartMatch : Command()
  object EndMatch : Command()
  object Browse : Command()
  object StopBrowse : Command()
  object OpenBay : Command()
  object OpenMenu : Command()
  object CloseMenu : Command()
  data class PickMap(val id: String) : Command()
  data class SetBots(val n: Int) : Command()
  data class SetMode(val mode: Mode) : Command()
  data class SetSkill(val skill: Int) : Command()
}

/** Everything the menu, the terminal and the roster board display. Compose state, so panels redraw by themselves. */
object GameState {
  var stage by mutableStateOf(Stage.MENU)
  var menuOpen by mutableStateOf(true)
  /** Which page the main menu's middle column shows. */
  var menuPage by mutableStateOf(MenuPage.LOBBY)
  var name by mutableStateOf("Pilot${(100..999).random()}")
  var status by mutableStateOf("")
  var servers by mutableStateOf(listOf<ServerInfo>())
  var browsing by mutableStateOf(false)
  var players by mutableStateOf(listOf<PlayerInfo>())
  var myId by mutableIntStateOf(0)
  var isHost by mutableStateOf(true)
  /** True while in an online lobby, hosting or joined. False when playing alone. */
  var connected by mutableStateOf(false)
  var connecting by mutableStateOf(false)
  var map by mutableStateOf("desert")
  var myReady by mutableStateOf(false)
  var ipText by mutableStateOf("")
  /** How many AI mechs the host adds to the next match. */
  var botCount by mutableIntStateOf(2)
  /** Scoreboard of the running match, keyed by player id (bots have negative ids). */
  var scores by mutableStateOf(mapOf<Int, Score>())
  /** The last few kills, newest last. */
  var feed by mutableStateOf(listOf<String>())
  var mode by mutableStateOf(Mode.DEATHMATCH)
  /** Bot difficulty: 0 easy, 1 normal, 2 hard. */
  var skill by mutableIntStateOf(1)
  /** Deathmatch: kills to win. */
  var killLimit by mutableIntStateOf(10)
  /** Seconds left in the match (deathmatch) or until the next wave (survival). */
  var clock by mutableIntStateOf(0)
  var wave by mutableIntStateOf(0)
  /** Survival: lives left per pilot id. */
  var lives by mutableStateOf(mapOf<Int, Int>())
  /** Set when the match is over: the headline and the final lines shown on the HUD and menu. */
  var resultTitle by mutableStateOf("")
  var resultLines by mutableStateOf(listOf<String>())
  /** Team Battle: kills per team. King of the Hill: points per team/pilot. Keyed by team id (TeamIds) or pilot id. */
  var teamScore by mutableStateOf(mapOf<Int, Int>())
  /** King of the Hill: who holds the hill right now (team or pilot id, 0 = nobody, -1 = contested). */
  var hillOwner by mutableIntStateOf(0)
  const val TEAM_LIMIT = 25
  const val HILL_LIMIT = 100

  const val MAX_BOTS = 5
  val SKILLS = listOf("Easy", "Normal", "Hard")
  /** Deathmatch length in seconds. */
  const val MATCH_TIME = 8 * 60
  const val SURVIVAL_LIVES = 3

  fun say(line: String) { feed = (feed + line).takeLast(5) }

  val MAPS = listOf("desert" to "Dune Basin", "frost" to "Frost Rift")
  val mapLabel get() = MAPS.firstOrNull { it.first == map }?.second ?: map

  private val queue = ConcurrentLinkedQueue<Command>()
  fun send(c: Command) { queue.add(c) }
  fun poll(): Command? = queue.poll()

  val allReady get() = players.isNotEmpty() && players.all { it.ready || it.host }
}
