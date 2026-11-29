@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.mechbuilder.vr.mech

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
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
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Bg = Color(0xFF0E1116)
private val Panel = Color(0xFF181D25)
private val Card = Color(0xFF222934)
private val Hot = Color(0xFFF87010)
private val Cyan = Color(0xFF29D9FF)
private val Dim = Color(0xFF8FA0B5)
private val Bad = Color(0xFFFF5A4D)
private val Warn = Color(0xFFFFC53D)

private val PALETTE = listOf(
    0xFFF87010, 0xFFE03A2E, 0xFFFACC1A, 0xFF4CAF50, 0xFF1E88E5, 0xFF7E57C2,
    0xFFEC407A, 0xFFEEEEEE, 0xFF9AA5B1, 0xFF4B5563, 0xFF2A2F38, 0xFF0B0D10,
).map { it.toInt() }

@Composable
fun MechBayPanel() {
  val bp = BayState.blueprint
  val stats = StatCalc.compute(bp)
  Row(
      Modifier.fillMaxSize().clip(RoundedCornerShape(28.dp)).background(Bg).padding(20.dp),
      horizontalArrangement = Arrangement.spacedBy(18.dp),
  ) {
    Tabs(Modifier.width(260.dp).fillMaxHeight())
    Box(Modifier.weight(1f).fillMaxHeight().clip(RoundedCornerShape(20.dp)).background(Panel).padding(18.dp)) {
      when (BayState.page) {
        BayState.Page.PAINT -> PaintView(bp)
        BayState.Page.SAVES -> SavesView()
        BayState.Page.WORKSHOP -> WorkshopView()
        BayState.Page.FORGE -> ForgeView()
        BayState.Page.CONTROLS -> ControlsView()
        BayState.Page.LOGIC -> LogicView()
        BayState.Page.SLOT -> SlotView(BayState.slot, bp)
      }
    }
    StatsView(stats, Modifier.width(430.dp).fillMaxHeight())
  }
}

@Composable
private fun TabButton(label: String, on: Boolean, hint: String = "", onClick: () -> Unit) {
  Box(
      Modifier.fillMaxWidth().height(48.dp).clip(RoundedCornerShape(12.dp))
          .background(if (on) Hot else Panel)
          .clickable(onClick = onClick).padding(horizontal = 16.dp),
      contentAlignment = Alignment.CenterStart,
  ) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text(label, color = if (on) Color.Black else Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      if (hint.isNotEmpty()) Text(hint, color = if (on) Color.Black else Dim, fontSize = 15.sp)
    }
  }
}

@Composable
private fun Tabs(modifier: Modifier) {
  val bp = BayState.blueprint
  Column(modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Text("MECH BAY", color = Hot, fontSize = 30.sp, fontWeight = FontWeight.Black)
    LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
      if (BayState.inCockpit) {
        item(key = "c_controls") { TabButton("Controls", BayState.page == BayState.Page.CONTROLS, "place + edit") { BayState.page = BayState.Page.CONTROLS } }
        item(key = "c_logic") { TabButton("Logic", BayState.page == BayState.Page.LOGIC, "code") { BayState.page = BayState.Page.LOGIC } }
        item(key = "c_exit") { TabButton("Exit cockpit", false) { BayState.wantsExit = true } }
        return@LazyColumn
      }
      var group = ""
      Slot.values().forEach { slot ->
        if (slot.group != group) {
          group = slot.group
          val g = group
          item(key = "g_$g") { Text(g.uppercase(), color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp)) }
        }
        item(key = slot.name) {
          val hint = if (bp.parts[slot] == null) "empty" else if (bp.part(slot)?.isCustom == true) "★" else ""
          TabButton(slot.label, BayState.page == BayState.Page.SLOT && BayState.slot == slot, hint) { BayState.open(slot) }
        }
      }
      item(key = "g_tools") { Text("TOOLS", color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp)) }
      item(key = "workshop") { TabButton("Workshop", BayState.page == BayState.Page.WORKSHOP, "build parts") { BayState.page = BayState.Page.WORKSHOP } }
      item(key = "forge") { TabButton("Weapon Malyu", BayState.page == BayState.Page.FORGE, "build guns") { BayState.page = BayState.Page.FORGE } }
      item(key = "controls") { TabButton("Controls", BayState.page == BayState.Page.CONTROLS, "any number") { BayState.page = BayState.Page.CONTROLS } }
      item(key = "logic") { TabButton("Logic", BayState.page == BayState.Page.LOGIC, "code it") { BayState.page = BayState.Page.LOGIC } }
      item(key = "paint") { TabButton("Paint", BayState.page == BayState.Page.PAINT) { BayState.page = BayState.Page.PAINT } }
      item(key = "saves") { TabButton("Save / Load", BayState.page == BayState.Page.SAVES) { BayState.page = BayState.Page.SAVES } }
    }
  }
}

@Composable
private fun SlotView(slot: Slot, bp: MechBlueprint) {
  val parts = PartCatalog.forSlot(slot)
  val current = bp.parts[slot]
  Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text(slot.label.uppercase(), color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      if (slot.mirror() != null) {
        Pill(if (BayState.mirror) "Mirror L/R: on" else "Mirror L/R: off", BayState.mirror) { BayState.mirror = !BayState.mirror }
      }
    }
    if (current != null) SizeRow(slot, bp.scale(slot))
    LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
      if (slot.optional) item { PartCard(null, current == null) { BayState.pick(slot, null) } }
      items(parts) { p -> PartCard(p, p.id == current) { BayState.pick(slot, p.id) } }
      if (parts.none { it.isCustom }) item {
        Text("Nothing of yours here yet. Open Workshop to build one.", color = Dim, fontSize = 17.sp, modifier = Modifier.padding(8.dp))
      }
    }
  }
}

@Composable
fun Pill(text: String, on: Boolean = false, onClick: () -> Unit) {
  Text(
      text, color = if (on) Color.Black else Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold,
      modifier = Modifier.clip(RoundedCornerShape(12.dp)).background(if (on) Cyan else Card).clickable(onClick = onClick).padding(horizontal = 16.dp, vertical = 10.dp),
  )
}

@Composable
private fun SizeRow(slot: Slot, s: PartScale) {
  Row(
      Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Card).padding(10.dp),
      horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically,
  ) {
    Text("SIZE", color = Dim, fontSize = 16.sp)
    listOf("Wide" to s.x, "Tall" to s.y, "Long" to s.z).forEachIndexed { axis, (label, v) ->
      Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Pill("−") { BayState.nudgeScale(slot, axis, -0.1f) }
        Text("$label %.1f".format(v), color = Color.White, fontSize = 17.sp)
        Pill("+") { BayState.nudgeScale(slot, axis, 0.1f) }
      }
    }
    Pill("Reset") { BayState.resetScale(slot) }
  }
}

private val SHOWN = listOf("armor" to "Armor", "mass" to "Mass", "power" to "Power", "speed" to "Speed", "capacity" to "Load",
    "damage" to "Dmg", "rate" to "Rate", "range" to "Range", "sensor" to "Sensor", "heatCap" to "Cooling", "shield" to "Shield")

@Composable
private fun PartCard(p: PartDef?, selected: Boolean, onPick: () -> Unit) {
  Column(
      Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(Card)
          .border(BorderStroke(if (selected) 3.dp else 0.dp, if (selected) Hot else Color.Transparent), RoundedCornerShape(16.dp))
          .clickable(onClick = onPick).padding(16.dp),
      verticalArrangement = Arrangement.spacedBy(6.dp),
  ) {
    Text((p?.name ?: "None") + if (p?.isCustom == true) "  ★" else "", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Bold)
    if (p == null) { Text("Leave this slot empty.", color = Dim, fontSize = 18.sp); return@Column }
    Text(p.desc, color = Dim, fontSize = 18.sp)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      SHOWN.forEach { (k, label) ->
        val v = p.stats[k] ?: return@forEach
        if (v == 0f) return@forEach
        val txt = if (v == v.toInt().toFloat()) v.toInt().toString() else "%.1f".format(v)
        Text("$label ${if (v > 0 && k == "power") "+" else ""}$txt", color = Color.White, fontSize = 16.sp,
            modifier = Modifier.clip(RoundedCornerShape(8.dp)).background(Color(0xFF2F3947)).padding(horizontal = 10.dp, vertical = 4.dp))
      }
    }
  }
}

@Composable
private fun PaintView(bp: MechBlueprint) {
  Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
    Text("PAINT", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    Layer("Primary armor", bp.paint.primary) { BayState.setPaint(bp.paint.copy(primary = it)) }
    Layer("Secondary plates", bp.paint.secondary) { BayState.setPaint(bp.paint.copy(secondary = it)) }
    Layer("Accent stripes", bp.paint.accent) { BayState.setPaint(bp.paint.copy(accent = it)) }
  }
}

@Composable
private fun Layer(label: String, current: Int, onPick: (Int) -> Unit) {
  Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Text(label, color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
      PALETTE.forEach { col ->
        Box(
            Modifier.size(64.dp).clip(RoundedCornerShape(14.dp)).background(Color(col))
                .border(BorderStroke(if (col == current) 4.dp else 1.dp, if (col == current) Color.White else Color(0xFF3A4452)), RoundedCornerShape(14.dp))
                .clickable { onPick(col) },
        )
      }
    }
  }
}

@Composable
private fun SavesView() {
  Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Text("SAVE / LOAD", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    for (i in 0 until 3) {
      val name = "Mech ${i + 1}"
      val exists = BayState.savedNames.contains(name)
      Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(Card).padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(name + if (exists) "" else "  (empty)", color = Color.White, fontSize = 24.sp, modifier = Modifier.weight(1f))
        Button(onClick = { BayState.wantsSave = i }, colors = ButtonDefaults.buttonColors(containerColor = Hot, contentColor = Color.Black)) { Text("Save", fontSize = 20.sp) }
        Spacer(Modifier.width(10.dp))
        Button(onClick = { BayState.wantsLoad = i }, enabled = exists, colors = ButtonDefaults.buttonColors(containerColor = Cyan, contentColor = Color.Black)) { Text("Load", fontSize = 20.sp) }
      }
    }
    if (BayState.toast.isNotEmpty()) Text(BayState.toast, color = Warn, fontSize = 18.sp)
  }
}

@Composable
private fun StatsView(s: MechStats, modifier: Modifier) {
  Column(modifier.clip(RoundedCornerShape(20.dp)).background(Panel).padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Text("STATS", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    Bar("Weight", "%.0f / %.0f".format(s.load, s.capacity), if (s.capacity > 0) s.load / s.capacity else 0f, if (s.load > s.capacity) Bad else Cyan)
    Bar("Power spare", "%+.0f".format(s.powerBalance), (s.powerBalance / 300f).coerceIn(0f, 1f), if (s.powerBalance < 0) Bad else Cyan)
    Bar("Armor", "%.0f".format(s.armor), (s.armor / 1200f).coerceIn(0f, 1f), Cyan)
    Bar("Top speed", "%.0f".format(s.topSpeed), (s.topSpeed / 60f).coerceIn(0f, 1f), Cyan)
    Bar("Damage / sec", "%.0f".format(s.damagePerSecond), (s.damagePerSecond / 400f).coerceIn(0f, 1f), Hot)
    Bar("Height", "%.1f m".format(s.height), (s.height / 9f).coerceIn(0f, 1f), Cyan)
    Bar("Heat", "%.0f / %.0f".format(s.heatPerSecond, s.heatCapacity), if (s.heatCapacity > 0) (s.heatPerSecond / s.heatCapacity).coerceIn(0f, 1f) else 0f, Warn)
    Text("Sensors %.1fx   ${if (s.canJump) "Can jump" else "No jump"}   Shield %.0f".format(s.sensorRange, s.shield), color = Dim, fontSize = 17.sp)
    s.problems.forEach { Text("✖ $it", color = Bad, fontSize = 18.sp) }
    s.warnings.forEach { Text("! $it", color = Warn, fontSize = 18.sp) }
    Spacer(Modifier.weight(1f))
    Button(
        onClick = { if (BayState.inCockpit) BayState.wantsExit = true else BayState.wantsCockpit = true }, enabled = s.deployable || BayState.inCockpit,
        modifier = Modifier.fillMaxWidth().height(72.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Hot, contentColor = Color.Black),
    ) { Text(if (BayState.inCockpit) "EXIT COCKPIT" else "ENTER COCKPIT", fontSize = 24.sp, fontWeight = FontWeight.Black) }
  }
}

@Composable
private fun Bar(label: String, value: String, frac: Float, color: Color) {
  Column {
    Row(Modifier.fillMaxWidth()) {
      Text(label, color = Color.White, fontSize = 18.sp, modifier = Modifier.weight(1f))
      Text(value, color = Dim, fontSize = 18.sp)
    }
    LinearProgressIndicator(progress = { frac.coerceIn(0f, 1f) }, modifier = Modifier.fillMaxWidth().height(10.dp).clip(RoundedCornerShape(5.dp)), color = color, trackColor = Card)
  }
}
