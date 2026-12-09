@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.mechbuilder.vr.game

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.mechbuilder.vr.ui.Heading
import com.mechbuilder.vr.ui.HoloButton
import com.mechbuilder.vr.ui.HoloChip
import com.mechbuilder.vr.ui.Label
import com.mechbuilder.vr.ui.Ui
import com.mechbuilder.vr.ui.card
import com.mechbuilder.vr.ui.glass
import com.mechbuilder.vr.ui.inset

private val Card = Ui.Card
private val Hot = Ui.Hot
private val Cyan = Ui.Cyan
private val Dim = Ui.Dim
private val Good = Ui.Good
private val Warn = Ui.Warn
private val Bad = Ui.Bad

@Composable
private fun Big(text: String, color: Color = Hot, enabled: Boolean = true, h: Dp = 96.dp, size: TextUnit = 32.sp, onClick: () -> Unit) =
    HoloButton(text, color, enabled, Modifier.fillMaxWidth(), h, size, onClick)

/** Small button; a [Ui.Neutral] colour means "not selected". */
@Composable
private fun Small(text: String, color: Color = Cyan, enabled: Boolean = true, size: TextUnit = 24.sp, onClick: () -> Unit) =
    HoloChip(text, color, on = color != Ui.Neutral, enabled = enabled, size = size, onClick = onClick)

@Composable
private fun Field(value: String, width: Dp, size: TextUnit = 28.sp, onChange: (String) -> Unit) {
  BasicTextField(
      value = value, onValueChange = onChange, singleLine = true,
      textStyle = TextStyle(color = Ui.Text, fontSize = size, fontWeight = FontWeight.SemiBold), cursorBrush = SolidColor(Cyan),
      modifier = Modifier.width(width).clip(RoundedCornerShape(12.dp)).background(Color(0xFF070B10))
          .border(BorderStroke(2.dp, Brush.horizontalGradient(listOf(Cyan.copy(alpha = 0.7f), Ui.Line))), RoundedCornerShape(12.dp)).padding(14.dp),
  )
}

private fun swatch(c: Int) = Color(c)

@Composable
private fun Key(button: String, what: String) {
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
    Box(Modifier.size(38.dp).clip(RoundedCornerShape(19.dp)).background(Ui.CardHi).border(BorderStroke(1.5.dp, Cyan.copy(alpha = 0.6f)), RoundedCornerShape(19.dp)), contentAlignment = Alignment.Center) {
      Text(button, color = Ui.Text, fontSize = 20.sp, fontWeight = FontWeight.Black)
    }
    Text(what, color = Ui.Text, fontSize = 22.sp)
  }
}

// ============================================================================ shared pieces

@Composable
private fun ServerList(rows: Int = 6, size: TextUnit = 28.sp) {
  val list = GameState.servers
  if (list.isEmpty()) {
    Text(
        if (GameState.browsing) "Looking for games on this Wi-Fi..." else "Press Search to look for games on this Wi-Fi.",
        color = Dim, fontSize = size,
    )
    Text("No luck? Ask your friend for the IP shown on their terminal and type it below.", color = Dim, fontSize = size * 0.8f)
    return
  }
  LazyColumn(Modifier.fillMaxWidth().height((rows * 86).dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    items(list, key = { it.key }) { s ->
      Row(
          Modifier.fillMaxWidth().card(14.dp).padding(14.dp),
          verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp),
      ) {
        Column(Modifier.weight(1f)) {
          Text(s.name, color = Color.White, fontSize = size, fontWeight = FontWeight.Bold)
          Text("${s.players}/${s.max} pilots  ·  ${s.state}  ·  ${s.address}", color = Dim, fontSize = size * 0.7f)
        }
        Small("JOIN", Good, enabled = s.players < s.max && !GameState.connecting) { GameState.send(Command.Join(s.address, s.port)) }
      }
    }
  }
}

@Composable
private fun IpJoin(size: TextUnit = 28.sp) {
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
    Text("IP", color = Dim, fontSize = size)
    Field(GameState.ipText, 330.dp, size) { GameState.ipText = it.filter { c -> c.isDigit() || c == '.' }.take(15) }
    Small("JOIN", Good, enabled = GameState.ipText.length >= 7 && !GameState.connecting, size = size) {
      GameState.send(Command.Join(GameState.ipText, NetConfig.GAME_PORT))
    }
  }
}

@Composable
private fun StatusLine(size: TextUnit = 26.sp) {
  if (GameState.status.isNotEmpty()) Text(GameState.status, color = Warn, fontSize = size)
}

@Composable
private fun RosterRows(size: TextUnit, rowH: Dp) {
  Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
    GameState.players.forEach { p ->
      Row(Modifier.fillMaxWidth().height(rowH).card(14.dp, selected = p.ready || p.host, accent = Good).padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        Box(Modifier.size(size.value.dp * 0.8f).clip(RoundedCornerShape(6.dp)).background(swatch(p.primary)))
        Box(Modifier.size(size.value.dp * 0.8f).clip(RoundedCornerShape(6.dp)).background(swatch(p.secondary)))
        Text(p.name + if (p.host) "  ★" else "", color = Color.White, fontSize = size, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
        Text(p.mech, color = Dim, fontSize = size * 0.8f)
        Text(if (p.host) "HOST" else if (p.ready) "READY" else "waiting", color = if (p.ready || p.host) Good else Warn, fontSize = size * 0.85f, fontWeight = FontWeight.Bold)
      }
    }
  }
}

@Composable
private fun BotPicker(size: TextUnit = 26.sp) {
  val canEdit = GameState.isHost || !GameState.connected
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
    Text("BOTS", color = Dim, fontSize = size)
    Small("-", Ui.Neutral, enabled = canEdit && GameState.botCount > 0, size = size) { GameState.send(Command.SetBots(GameState.botCount - 1)) }
    Text("${GameState.botCount}", color = Color.White, fontSize = size * 1.3f, fontWeight = FontWeight.Black)
    Small("+", Ui.Neutral, enabled = canEdit && GameState.botCount < GameState.MAX_BOTS, size = size) { GameState.send(Command.SetBots(GameState.botCount + 1)) }
  }
}

/** Mode and bot difficulty, editable by the host (or a solo player). */
@Composable
private fun MatchSetup(size: TextUnit = 24.sp) {
  val canEdit = GameState.isHost || !GameState.connected
  Column(Modifier.fillMaxWidth().inset(16.dp).padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Label("Mode", size * 0.75f)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
      Mode.values().forEach { m ->
        Small(m.label, if (GameState.mode == m) Hot else Ui.Neutral, enabled = canEdit, size = size * 0.8f) { GameState.send(Command.SetMode(m)) }
      }
    }
    Text(GameState.mode.blurb, color = Dim, fontSize = size * 0.7f)
    Label("Bot skill", size * 0.75f)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
      GameState.SKILLS.forEachIndexed { i, label ->
        Small(label, if (GameState.skill == i) Cyan else Ui.Neutral, enabled = canEdit, size = size * 0.8f) { GameState.send(Command.SetSkill(i)) }
      }
    }
    if (GameState.mode.pvp) BotPicker(size * 0.9f)
  }
}

@Composable
private fun Scoreboard(size: TextUnit, rowH: Dp) {
  val rows = GameState.scores.entries.sortedWith(compareByDescending<Map.Entry<Int, Score>> { it.value.kills }.thenBy { it.value.deaths })
  val survival = GameState.mode == Mode.SURVIVAL
  Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    if (survival) Text("Wave ${GameState.wave}", color = Hot, fontSize = size, fontWeight = FontWeight.Black)
    if (GameState.mode == Mode.TEAM) Text("RED ${GameState.teamScore[TeamIds.RED] ?: 0}  :  ${GameState.teamScore[TeamIds.BLUE] ?: 0} BLUE   (first to ${GameState.TEAM_LIMIT})", color = Color.White, fontSize = size, fontWeight = FontWeight.Black)
    if (GameState.mode == Mode.KOTH) Text("Hill points: " + GameState.teamScore.entries.sortedByDescending { it.value }.take(4).joinToString("   ") { e ->
      val name = GameState.scores[e.key - 1]?.name ?: if (e.key < 0 || e.key == com.mechbuilder.vr.combat.BOT_TEAM) "Bots" else "Team ${e.key}"
      "$name ${e.value}" } + "   (first to ${GameState.HILL_LIMIT})", color = Color.White, fontSize = size * 0.8f, fontWeight = FontWeight.Bold)
    Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) {
      Text("PILOT", color = Dim, fontSize = size * 0.7f, modifier = Modifier.weight(1f))
      Text("K", color = Dim, fontSize = size * 0.7f, modifier = Modifier.width(80.dp))
      Text(if (survival) "LIVES" else "D", color = Dim, fontSize = size * 0.7f, modifier = Modifier.width(110.dp))
    }
    rows.forEach { (id, sc) ->
      Row(Modifier.fillMaxWidth().height(rowH).card(12.dp).padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
        val teamCol = when (com.mechbuilder.vr.combat.Teams.assign[id]) { TeamIds.RED -> Color(0xFFFF6B5E); TeamIds.BLUE -> Color(0xFF6BA8FF); else -> null }
        Text(sc.name + if (sc.bot) "  (bot)" else "", color = teamCol ?: if (sc.bot) Warn else Color.White, fontSize = size, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
        Text("${sc.kills}", color = Good, fontSize = size, fontWeight = FontWeight.Black, modifier = Modifier.width(80.dp))
        Text(if (survival) "${GameState.lives[id] ?: 0}" else "${sc.deaths}", color = Bad, fontSize = size, fontWeight = FontWeight.Black, modifier = Modifier.width(110.dp))
      }
    }
    GameState.feed.forEach { Text(it, color = Dim, fontSize = size * 0.7f) }
  }
}

// ============================================================================ main menu

/** Rank, credits and lifetime record, with progress to the next rank. */
@Composable
private fun CareerCard() {
  val p = com.mechbuilder.vr.career.Profile
  Column(Modifier.fillMaxWidth().card(16.dp).padding(horizontal = 18.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text(p.rankName.uppercase(), color = Ui.Yellow, fontSize = 30.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp, modifier = Modifier.weight(1f))
      Text("${p.credits} credits", color = Ui.Text, fontSize = 26.sp, fontWeight = FontWeight.Bold)
    }
    com.mechbuilder.vr.ui.MeterBar(p.rankProgress, Ui.Yellow, 12.dp)
    Text(
        (p.nextRankXp?.let { "${p.xp} / $it XP   " } ?: "${p.xp} XP   MAX RANK   ") +
            "${p.matches} matches · ${p.wins} wins · ${p.kills} kills / ${p.deaths} deaths",
        color = Dim, fontSize = 19.sp,
    )
  }
}

/** The floating menu at the start (and from the A button): play, host, find a game, open the mech bay. */
@Composable
fun MainMenuPanel() {
  Row(Modifier.fillMaxSize().glass(36.dp).padding(36.dp), horizontalArrangement = Arrangement.spacedBy(32.dp)) {
    Column(Modifier.width(560.dp).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(16.dp)) {
      Text("MECH BUILDER", color = Hot, fontSize = 68.sp, fontWeight = FontWeight.Black, letterSpacing = 3.sp)
      Text("Build it. Code it. Take it to the dunes.", color = Dim, fontSize = 26.sp)
      CareerCard()
      Big(if (GameState.connected) "LOBBY" else "PLAY SOLO") { GameState.send(if (GameState.connected) Command.CloseMenu else Command.Solo) }
      Big("HOST A GAME", Cyan, enabled = !GameState.connected && !GameState.connecting) { GameState.send(Command.Host) }
      Big("MECH BAY", Ui.Yellow) { GameState.send(Command.OpenBay) }
      Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        val page = GameState.menuPage
        fun toggle(p: MenuPage) { GameState.menuPage = if (page == p) MenuPage.LOBBY else p }
        HoloButton("SETTINGS", if (page == MenuPage.SETTINGS) Ui.Cyan else Ui.Neutral, modifier = Modifier.weight(1f), height = 80.dp, size = 22.sp) { toggle(MenuPage.SETTINGS) }
        HoloButton("CAREER", if (page == MenuPage.CAREER) Ui.Yellow else Ui.Neutral, modifier = Modifier.weight(1f), height = 80.dp, size = 22.sp) { toggle(MenuPage.CAREER) }
        HoloButton("CLOSE", Ui.Neutral, modifier = Modifier.weight(1f), height = 80.dp, size = 22.sp) { GameState.menuPage = MenuPage.LOBBY; GameState.send(Command.CloseMenu) }
      }
    }
    Column(Modifier.weight(1f).fillMaxHeight().inset(24.dp).padding(28.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
      if (GameState.menuPage == MenuPage.SETTINGS) {
        com.mechbuilder.vr.ui.SettingsView()
      } else if (GameState.menuPage == MenuPage.CAREER) {
        com.mechbuilder.vr.ui.CareerView()
      } else if (GameState.stage == Stage.MATCH) {
        Heading("SCOREBOARD", Cyan, 36.sp)
        Scoreboard(30.sp, 62.dp)
        Small(if (GameState.isHost || !GameState.connected) "END MATCH" else "LEAVE MATCH", Bad, size = 28.sp) { GameState.send(Command.EndMatch) }
      } else {
      Row(verticalAlignment = Alignment.CenterVertically) {
        Heading("JOIN A GAME", Cyan, 36.sp, Modifier.weight(1f))
        Small(if (GameState.browsing) "SEARCHING" else "SEARCH", Cyan) { GameState.send(Command.Browse) }
      }
      if (GameState.connected) {
        Text("You are in a lobby.", color = Good, fontSize = 30.sp)
        RosterRows(30.sp, 70.dp)
        Small("LEAVE LOBBY", Bad, size = 28.sp) { GameState.send(Command.Leave) }
      } else {
        ServerList(rows = 5)
        IpJoin()
      }
      }
      StatusLine()
    }
    Column(Modifier.width(380.dp).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
      Label("Pilot name", 20.sp)
      Field(GameState.name, 380.dp) { GameState.name = it.take(14) }
      Column(Modifier.fillMaxWidth().inset(16.dp).padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Label("Controls", 18.sp)
        Key("Y", "mech bay"); Key("X", "tool wheel"); Key("A", "this menu")
        Text("Left stick walks, right stick turns. In the mech, B jumps; look to aim, cockpit triggers fire.", color = Dim, fontSize = 19.sp)
      }
      if (GameState.stage != Stage.MATCH) MatchSetup(24.sp)
    }
  }
}

// ============================================================================ terminal

/** The lobby computer. Same functions as the menu, laid out for a desk monitor. */
@Composable
fun TerminalPanel() {
  Column(Modifier.fillMaxSize().glass(20.dp).padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Heading("PILOT TERMINAL", Cyan, 36.sp, Modifier.weight(1f))
      Text(
          when {
              GameState.stage == Stage.MATCH -> "MATCH"
              GameState.connected -> if (GameState.isHost) "HOSTING" else "CONNECTED"
              else -> "OFFLINE"
          },
          color = if (GameState.connected) Good else Warn, fontSize = 30.sp, fontWeight = FontWeight.Bold,
      )
    }
    when {
      GameState.stage == Stage.MATCH -> {
        Text("Match in progress on ${GameState.mapLabel}.", color = Color.White, fontSize = 32.sp)
        Scoreboard(28.sp, 56.dp)
        Small(if (GameState.isHost || !GameState.connected) "END MATCH" else "LEAVE MATCH", Bad) { GameState.send(Command.EndMatch) }
      }
      GameState.connected || GameState.stage == Stage.LOBBY && GameState.players.isNotEmpty() -> {
        Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(24.dp)) {
          Column(Modifier.weight(1.3f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Label("Pilots", 20.sp)
            RosterRows(28.sp, 62.dp)
          }
          Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Label("Map", 20.sp)
            GameState.MAPS.forEach { (id, label) ->
              Small(label, if (GameState.map == id) Hot else Ui.Neutral, enabled = GameState.isHost || !GameState.connected) { GameState.send(Command.PickMap(id)) }
            }
            MatchSetup(22.sp)
            if (GameState.connected) Big(if (GameState.myReady) "NOT READY" else "READY", if (GameState.myReady) Warn else Good, enabled = !GameState.isHost, h = 80.dp, size = 30.sp) { GameState.send(Command.ToggleReady) }
            Big(if (GameState.isHost || !GameState.connected) "START MATCH" else "WAITING FOR HOST", Hot, enabled = (GameState.isHost || !GameState.connected) && (GameState.allReady || !GameState.connected), h = 90.dp, size = 32.sp) { GameState.send(Command.StartMatch) }
            if (GameState.connected) Small("LEAVE LOBBY", Bad) { GameState.send(Command.Leave) }
          }
        }
      }
      else -> {
        Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(24.dp)) {
          Column(Modifier.width(300.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Big("HOST", Cyan, enabled = !GameState.connecting, h = 90.dp, size = 32.sp) { GameState.send(Command.Host) }
            Big("SOLO", Hot, h = 90.dp, size = 32.sp) { GameState.send(Command.Solo) }
            Small(if (GameState.browsing) "SEARCHING" else "SEARCH", Cyan) { GameState.send(Command.Browse) }
          }
          Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Label("Games on this Wi-Fi", 20.sp)
            ServerList(rows = 2, size = 24.sp)
            IpJoin(24.sp)
            MatchSetup(22.sp)
          }
        }
      }
    }
    StatusLine()
  }
}

// ============================================================================ roster board

/** The big wall board: who is in the lobby and who is ready. Large type, readable from across the hangar. */
@Composable
fun RosterPanel() {
  Column(Modifier.fillMaxSize().glass(28.dp).padding(60.dp), verticalArrangement = Arrangement.spacedBy(28.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Heading("DEPLOYMENT BOARD", Hot, 100.sp, Modifier.weight(1f))
      Text(GameState.mapLabel.uppercase(), color = Cyan, fontSize = 72.sp, fontWeight = FontWeight.Black, letterSpacing = 4.sp)
    }
    Text(
        when {
            GameState.stage == Stage.MATCH -> "MATCH IN PROGRESS"
            GameState.connected -> if (GameState.isHost) "Hosting. Everyone ready? Start from the terminal." else "Connected. Press READY at the terminal."
            else -> "Not online. Use the terminal to host or join a game."
        },
        color = Dim, fontSize = 56.sp,
    )
    if (GameState.players.isEmpty()) Text("No pilots yet.", color = Dim, fontSize = 70.sp)
    RosterRows(78.sp, 130.dp)
  }
}
