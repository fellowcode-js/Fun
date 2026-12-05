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
import com.mechbuilder.vr.career.Profile
import com.mechbuilder.vr.ui.Heading
import com.mechbuilder.vr.ui.HoloButton
import com.mechbuilder.vr.ui.HoloChip
import com.mechbuilder.vr.ui.HoloTab
import com.mechbuilder.vr.ui.Label
import com.mechbuilder.vr.ui.MeterBar
import com.mechbuilder.vr.ui.Ui
import com.mechbuilder.vr.ui.card
import com.mechbuilder.vr.ui.glass
import com.mechbuilder.vr.ui.inset

private val Card = Ui.Card
private val Hot = Ui.Hot
private val Cyan = Ui.Cyan
private val Dim = Ui.Dim
private val Bad = Ui.Bad
private val Warn = Ui.Warn

private val PALETTE = listOf(
    0xFFF87010, 0xFFE03A2E, 0xFFFACC1A, 0xFF4CAF50, 0xFF1E88E5, 0xFF7E57C2,
    0xFFEC407A, 0xFFEEEEEE, 0xFF9AA5B1, 0xFF4B5563, 0xFF2A2F38, 0xFF0B0D10,
).map { it.toInt() }

@Composable
fun MechBayPanel() {
  val bp = BayState.blueprint
  val stats = StatCalc.compute(bp)
  Row(
      Modifier.fillMaxSize().glass(28.dp).padding(20.dp),
      horizontalArrangement = Arrangement.spacedBy(18.dp),
  ) {
    Tabs(Modifier.width(260.dp).fillMaxHeight())
    Box(Modifier.weight(1f).fillMaxHeight().inset(20.dp).padding(18.dp)) {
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
private fun TabButton(label: String, on: Boolean, hint: String = "", onClick: () -> Unit) = HoloTab(label, on, hint, onClick = onClick)

@Composable
private fun Tabs(modifier: Modifier) {
  val bp = BayState.blueprint
  Column(modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Heading("MECH BAY", Hot, 28.sp, Modifier.padding(bottom = 6.dp))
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
          item(key = "g_$g") { Label(g, 14.sp, Modifier.padding(top = 8.dp, start = 4.dp)) }
        }
        item(key = slot.name) {
          val hint = if (bp.parts[slot] == null) "empty" else if (bp.part(slot)?.isCustom == true) "★" else ""
          TabButton(slot.label, BayState.page == BayState.Page.SLOT && BayState.slot == slot, hint) { BayState.open(slot) }
        }
      }
      item(key = "g_tools") { Label("Tools", 14.sp, Modifier.padding(top = 8.dp, start = 4.dp)) }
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
      Heading(slot.label.uppercase(), Cyan, 22.sp, Modifier.weight(1f))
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
fun Pill(text: String, on: Boolean = false, onClick: () -> Unit) = HoloChip(text, Cyan, on = on, size = 18.sp, onClick = onClick)

@Composable
private fun SizeRow(slot: Slot, s: PartScale) {
  Row(
      Modifier.fillMaxWidth().card(14.dp).padding(10.dp),
      horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically,
  ) {
    Label("Size", 15.sp)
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
      Modifier.fillMaxWidth().card(16.dp, selected)
          .clickable(onClick = onPick).padding(16.dp),
      verticalArrangement = Arrangement.spacedBy(6.dp),
  ) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text((p?.name ?: "None") + if (p?.isCustom == true) "  ★" else "", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      if (p != null && !Profile.isOwned(p.id)) {
        val rankOk = Profile.rankOk(p.id)
        Text(if (rankOk) "${Profile.price(p.id)} cr" else "Rank ${Profile.RANKS[Profile.rankNeeded(p.id)].name}",
            color = if (rankOk) Ui.Yellow else Bad, fontSize = 18.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(end = 10.dp))
        HoloChip(if (Profile.canBuy(p.id)) "BUY" else "LOCKED", if (Profile.canBuy(p.id)) Ui.Good else Ui.Neutral, on = Profile.canBuy(p.id), enabled = true, size = 16.sp) {
          BayState.toast = Profile.buy(p.id)
        }
      }
    }
    if (p == null) { Text("Leave this slot empty.", color = Dim, fontSize = 18.sp); return@Column }
    Text(p.desc, color = Dim, fontSize = 18.sp)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      SHOWN.forEach { (k, label) ->
        val v = p.stats[k] ?: return@forEach
        if (v == 0f) return@forEach
        val txt = if (v == v.toInt().toFloat()) v.toInt().toString() else "%.1f".format(v)
        Text("$label ${if (v > 0 && k == "power") "+" else ""}$txt", color = Color.White, fontSize = 16.sp,
            modifier = Modifier.clip(RoundedCornerShape(8.dp)).background(Ui.CardHi).padding(horizontal = 10.dp, vertical = 4.dp))
      }
    }
  }
}

/** Ready-made colour schemes: primary armour, secondary plates, accent stripes. */
private val PRESETS = listOf(
    "Hazard" to Triple(0xFFF87010, 0xFF333B47, 0xFFFACC1A),
    "Forest" to Triple(0xFF4C7A3A, 0xFF2B3A2A, 0xFFC8B560),
    "Arctic" to Triple(0xFFE9EEF5, 0xFF7C8CA0, 0xFF2EA6D9),
    "Midnight" to Triple(0xFF1E2A55, 0xFF0E1226, 0xFF2EDBFF),
    "Crimson" to Triple(0xFFB3202A, 0xFF2A2A2E, 0xFFEAEAEA),
    "Sandstorm" to Triple(0xFFC9A66B, 0xFF6B5A3A, 0xFFE8E0C8),
    "Toxic" to Triple(0xFF7ED321, 0xFF1B1F1A, 0xFFF5E62A),
    "Royal" to Triple(0xFF6A2BC9, 0xFF24203A, 0xFFF5C542),
)

/** A random but harmonious scheme: one hue for the armour, a dark desaturated plate colour and a contrasting accent. */
private fun randomScheme(): PaintScheme {
  val h = (Math.random() * 360).toFloat()
  fun hsv(hue: Float, s: Float, v: Float) = android.graphics.Color.HSVToColor(floatArrayOf(((hue % 360f) + 360f) % 360f, s, v))
  return PaintScheme(
      primary = hsv(h, 0.55f + (Math.random() * 0.4).toFloat(), 0.7f + (Math.random() * 0.3).toFloat()),
      secondary = hsv(h + 20f, 0.25f, 0.18f + (Math.random() * 0.15).toFloat()),
      accent = hsv(h + 150f + (Math.random() * 60).toFloat(), 0.85f, 0.95f),
  )
}

@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
private fun PaintView(bp: MechBlueprint) {
  Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
    Heading("PAINT", Cyan, 22.sp)
    Label("Presets")
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
      PRESETS.forEach { (name, c) ->
        Row(
            Modifier.card(12.dp, selected = bp.paint.primary == c.first.toInt() && bp.paint.secondary == c.second.toInt())
                .clickable { BayState.setPaint(PaintScheme(c.first.toInt(), c.second.toInt(), c.third.toInt())) }.padding(horizontal = 12.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
          listOf(c.first, c.second, c.third).forEach { Box(Modifier.size(18.dp).clip(RoundedCornerShape(5.dp)).background(Color(it.toInt()))) }
          Text(name, color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.Bold)
        }
      }
      Pill("Random", false) { BayState.setPaint(randomScheme()) }
      Pill("Swap 1 / 2", false) { BayState.setPaint(bp.paint.copy(primary = bp.paint.secondary, secondary = bp.paint.primary)) }
    }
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
    Heading("SAVE / LOAD", Cyan, 22.sp)
    for (i in 0 until 3) {
      val name = "Mech ${i + 1}"
      val exists = BayState.savedNames.contains(name)
      Row(Modifier.fillMaxWidth().card(16.dp, exists, Cyan).padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(name + if (exists) "" else "  (empty)", color = Color.White, fontSize = 24.sp, modifier = Modifier.weight(1f))
        HoloChip("Save", Hot, size = 20.sp) { BayState.wantsSave = i }
        Spacer(Modifier.width(10.dp))
        HoloChip("Load", Cyan, enabled = exists, size = 20.sp) { BayState.wantsLoad = i }
      }
    }
    if (BayState.toast.isNotEmpty()) Text(BayState.toast, color = Warn, fontSize = 18.sp)
  }
}

@Composable
private fun StatsView(s: MechStats, modifier: Modifier) {
  Column(modifier.inset(20.dp).padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Heading("STATS", Cyan, 22.sp, Modifier.weight(1f))
      Text("${Profile.credits} cr  ·  ${Profile.rankName}", color = Ui.Yellow, fontSize = 18.sp, fontWeight = FontWeight.Bold)
    }
    Bar("Weight", "%.0f / %.0f".format(s.load, s.capacity), if (s.capacity > 0) s.load / s.capacity else 0f, if (s.load > s.capacity) Bad else Cyan)
    Bar("Power spare", "%+.0f".format(s.powerBalance), (s.powerBalance / 300f).coerceIn(0f, 1f), if (s.powerBalance < 0) Bad else Cyan)
    Bar("Armor", "%.0f".format(s.armor), (s.armor / 1200f).coerceIn(0f, 1f), Cyan)
    Bar("Top speed", "%.0f".format(s.topSpeed), (s.topSpeed / 60f).coerceIn(0f, 1f), Cyan)
    Bar("Damage / sec", "%.0f".format(s.damagePerSecond), (s.damagePerSecond / 400f).coerceIn(0f, 1f), Hot)
    Bar("Height", "%.1f m".format(s.height), (s.height / 9f).coerceIn(0f, 1f), Cyan)
    Bar("Heat", "%.0f / %.0f".format(s.heatPerSecond, s.heatCapacity), if (s.heatCapacity > 0) (s.heatPerSecond / s.heatCapacity).coerceIn(0f, 1f) else 0f, Warn)
    Text("Sensors %.1fx   ${if (s.canJump) "Can jump" else "No jump"}   Shield %.0f".format(s.sensorRange, s.shield), color = Dim, fontSize = 17.sp)
    if (BayState.toast.isNotEmpty() && BayState.page != BayState.Page.SAVES) Text(BayState.toast, color = Warn, fontSize = 17.sp)
    val locked = Profile.lockedIn(BayState.blueprint)
    if (locked.isNotEmpty()) Text("✖ Locked: ${locked.joinToString { it.name }}. Buy them (tap a card) or swap them out.", color = Bad, fontSize = 18.sp)
    s.problems.forEach { Text("✖ $it", color = Bad, fontSize = 18.sp) }
    s.warnings.forEach { Text("! $it", color = Warn, fontSize = 18.sp) }
    Spacer(Modifier.weight(1f))
    HoloButton(
        if (BayState.inCockpit) "EXIT COCKPIT" else "ENTER COCKPIT", Hot, enabled = (s.deployable && locked.isEmpty()) || BayState.inCockpit,
        height = 76.dp, size = 26.sp,
    ) { if (BayState.inCockpit) BayState.wantsExit = true else BayState.wantsCockpit = true }
  }
}

@Composable
private fun Bar(label: String, value: String, frac: Float, color: Color) {
  Column {
    Row(Modifier.fillMaxWidth()) {
      Text(label, color = Ui.Text, fontSize = 18.sp, modifier = Modifier.weight(1f))
      Text(value, color = Dim, fontSize = 18.sp, fontWeight = FontWeight.Bold)
    }
    MeterBar(frac, color, 10.dp, Modifier.fillMaxWidth().padding(top = 4.dp))
  }
}
