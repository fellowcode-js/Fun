@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.mechbuilder.vr.game

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Bg = Color(0xFF0E1116)
private val Panel = Color(0xFF181D25)
private val Card = Color(0xFF222934)
private val Hot = Color(0xFFF87010)
private val Cyan = Color(0xFF29D9FF)
private val Dim = Color(0xFF8FA0B5)
private val Good = Color(0xFF5BE38A)
private val Warn = Color(0xFFFFC53D)
private val Bad = Color(0xFFFF5A4D)

@Composable
private fun Big(text: String, color: Color = Hot, enabled: Boolean = true, h: Dp = 100.dp, size: TextUnit = 34.sp, onClick: () -> Unit) {
  Box(
      Modifier.fillMaxWidth().height(h).clip(RoundedCornerShape(18.dp)).background(if (enabled) color else Color(0xFF39414D))
          .clickable(enabled = enabled, onClick = onClick),
      contentAlignment = Alignment.Center,
  ) { Text(text, color = if (enabled) Color.Black else Dim, fontSize = size, fontWeight = FontWeight.Black) }
}

@Composable
private fun Small(text: String, color: Color = Cyan, enabled: Boolean = true, size: TextUnit = 26.sp, onClick: () -> Unit) {
  Text(
      text, color = if (enabled) Color.Black else Dim, fontSize = size, fontWeight = FontWeight.Bold,
      modifier = Modifier.clip(RoundedCornerShape(14.dp)).background(if (enabled) color else Color(0xFF39414D)).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 22.dp, vertical = 12.dp),
  )
}

@Composable
private fun Field(value: String, width: Dp, size: TextUnit = 28.sp, onChange: (String) -> Unit) {
  BasicTextField(
      value = value, onValueChange = onChange, singleLine = true,
      textStyle = TextStyle(color = Color.White, fontSize = size), cursorBrush = SolidColor(Cyan),
      modifier = Modifier.width(width).clip(RoundedCornerShape(12.dp)).background(Color(0xFF0B0E13)).border(BorderStroke(2.dp, Color(0xFF3A4452)), RoundedCornerShape(12.dp)).padding(14.dp),
  )
}

private fun swatch(c: Int) = Color(c)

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
          Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Card).padding(14.dp),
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
      Row(Modifier.fillMaxWidth().height(rowH).clip(RoundedCornerShape(14.dp)).background(Card).padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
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
    Small("-", Color(0xFF39414D), enabled = canEdit && GameState.botCount > 0, size = size) { GameState.send(Command.SetBots(GameState.botCount - 1)) }
    Text("${GameState.botCount}", color = Color.White, fontSize = size * 1.3f, fontWeight = FontWeight.Black)
    Small("+", Color(0xFF39414D), enabled = canEdit && GameState.botCount < GameState.MAX_BOTS, size = size) { GameState.send(Command.SetBots(GameState.botCount + 1)) }
  }
}

/** Mode and bot difficulty, editable by the host (or a solo player). */
@Composable
private fun MatchSetup(size: TextUnit = 24.sp) {
  val canEdit = GameState.isHost || !GameState.connected
  Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text("MODE", color = Dim, fontSize = size)
      Mode.values().forEach { m ->
        Small(m.label, if (GameState.mode == m) Hot else Color(0xFF39414D), enabled = canEdit, size = size) { GameState.send(Command.SetMode(m)) }
      }
    }
    Text(GameState.mode.blurb, color = Dim, fontSize = size * 0.75f)
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text("BOTS", color = Dim, fontSize = size)
      GameState.SKILLS.forEachIndexed { i, label ->
        Small(label, if (GameState.skill == i) Cyan else Color(0xFF39414D), enabled = canEdit, size = size) { GameState.send(Command.SetSkill(i)) }
      }
    }
    if (GameState.mode.pvp) BotPicker(size)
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
      Row(Modifier.fillMaxWidth().height(rowH).clip(RoundedCornerShape(12.dp)).background(Card).padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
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

/** The floating menu at the start (and from the A button): play, host, find a game, open the mech bay. */
@Composable
fun MainMenuPanel() {
  Row(Modifier.fillMaxSize().clip(RoundedCornerShape(36.dp)).background(Bg).padding(36.dp), horizontalArrangement = Arrangement.spacedBy(32.dp)) {
    Column(Modifier.width(560.dp).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(16.dp)) {
      Text("MECH BUILDER", color = Hot, fontSize = 72.sp, fontWeight = FontWeight.Black)
      Text("Build it. Code it. Take it to the dunes.", color = Dim, fontSize = 28.sp)
      Big(if (GameState.connected) "LOBBY" else "PLAY SOLO") { GameState.send(if (GameState.connected) Command.CloseMenu else Command.Solo) }
      Big("HOST A GAME", Cyan, enabled = !GameState.connected && !GameState.connecting) { GameState.send(Command.Host) }
      Big("MECH BAY", Color(0xFFFACC1A)) { GameState.send(Command.OpenBay) }
      Big("CLOSE MENU", Color(0xFF39414D), h = 80.dp, size = 28.sp) { GameState.send(Command.CloseMenu) }
    }
    Column(Modifier.weight(1f).fillMaxHeight().clip(RoundedCornerShape(24.dp)).background(Panel).padding(28.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
      if (GameState.stage == Stage.MATCH) {
        Text("SCOREBOARD", color = Cyan, fontSize = 40.sp, fontWeight = FontWeight.Bold)
        Scoreboard(30.sp, 62.dp)
        Small(if (GameState.isHost || !GameState.connected) "END MATCH" else "LEAVE MATCH", Bad, size = 28.sp) { GameState.send(Command.EndMatch) }
      } else {
      Row(verticalAlignment = Alignment.CenterVertically) {
        Text("JOIN A GAME", color = Cyan, fontSize = 40.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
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
      Text("PILOT NAME", color = Dim, fontSize = 24.sp)
      Field(GameState.name, 380.dp) { GameState.name = it.take(14) }
      Text("Y (left)  mech bay", color = Dim, fontSize = 24.sp)
      Text("X (left)  tool wheel", color = Dim, fontSize = 24.sp)
      Text("A (right)  this menu", color = Dim, fontSize = 24.sp)
      Text("Left stick walks, right stick turns.", color = Dim, fontSize = 24.sp)
      Text("In the mech: left stick drives,", color = Dim, fontSize = 24.sp)
      Text("right stick turns, right B jumps.", color = Dim, fontSize = 24.sp)
      Text("Look to aim, cockpit triggers fire.", color = Dim, fontSize = 24.sp)
      Text("Hold your gaze on an enemy to lock missiles.", color = Dim, fontSize = 22.sp)
      if (GameState.stage != Stage.MATCH) MatchSetup(22.sp)
    }
  }
}

// ============================================================================ terminal

/** The lobby computer. Same functions as the menu, laid out for a desk monitor. */
@Composable
fun TerminalPanel() {
  Column(Modifier.fillMaxSize().clip(RoundedCornerShape(20.dp)).background(Bg).padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text("PILOT TERMINAL", color = Cyan, fontSize = 40.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))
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
            Text("PILOTS", color = Dim, fontSize = 24.sp)
            RosterRows(28.sp, 62.dp)
          }
          Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("MAP", color = Dim, fontSize = 24.sp)
            GameState.MAPS.forEach { (id, label) ->
              Small(label, if (GameState.map == id) Hot else Color(0xFF39414D), enabled = GameState.isHost || !GameState.connected) { GameState.send(Command.PickMap(id)) }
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
            MatchSetup(20.sp)
          }
          Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("GAMES ON THIS WI-FI", color = Dim, fontSize = 24.sp)
            ServerList(rows = 3, size = 26.sp)
            IpJoin(26.sp)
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
  Column(Modifier.fillMaxSize().clip(RoundedCornerShape(28.dp)).background(Bg).padding(60.dp), verticalArrangement = Arrangement.spacedBy(28.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text("DEPLOYMENT BOARD", color = Hot, fontSize = 110.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))
      Text(GameState.mapLabel.uppercase(), color = Cyan, fontSize = 80.sp, fontWeight = FontWeight.Bold)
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
