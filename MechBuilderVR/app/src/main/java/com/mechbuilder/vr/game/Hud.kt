package com.mechbuilder.vr.game

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.mechbuilder.vr.ui.glass
import androidx.compose.foundation.border

/** One dot on the radar: x right, y ahead, both -1..1. kind 0 ally, 1 enemy pilot, 2 enemy bot, 3 objective. */
data class Blip(val x: Float, val y: Float, val kind: Int)

/** What the cockpit display shows. Written every frame by [GameSystem]; Compose only redraws when a value changes. */
object HudState {
  var hull by mutableIntStateOf(100)
  var shield by mutableIntStateOf(0)
  var heat by mutableIntStateOf(0)
  /** Zone health 0..100: head, left arm, right arm, legs, back, cockpit. */
  var head by mutableIntStateOf(100)
  var armL by mutableIntStateOf(100)
  var armR by mutableIntStateOf(100)
  var legs by mutableIntStateOf(100)
  var back by mutableIntStateOf(100)
  var core by mutableIntStateOf(100)
  var kills by mutableIntStateOf(0)
  var deaths by mutableIntStateOf(0)
  /** Seconds until you are back in a mech; 0 while alive. */
  var respawn by mutableIntStateOf(0)
  var speed by mutableIntStateOf(0)
  var banner by mutableStateOf("")
  /** Missile lock: 0 none, 1 locking, 2 locked. */
  var lock by mutableIntStateOf(0)
  /** Side of the last hit (0 front, 1 right, 2 back, 3 left) and how bright its marker still is (1 -> 0). */
  var hitSide by mutableIntStateOf(-1)
  var hitFlash by mutableStateOf(0f)
  var coolant by mutableIntStateOf(0)
  /** One line along the top: timer, wave, lives. */
  var top by mutableStateOf("")
  /** Short-lived callout in big letters (pickups, waves, streaks). */
  var callout by mutableStateOf("")
  /** One line per weapon: "L 24/30", "R RELOAD 1.2", "SL CHARGE 60%". */
  var ammo by mutableStateOf(listOf<String>())
  var dash by mutableStateOf("")
  var flares by mutableStateOf("")
  var missileWarn by mutableStateOf(false)
  var blips by mutableStateOf(listOf<Blip>())
  /** "Refinery   NE 045°" */
  var zone by mutableStateOf("")
  /** Close to the edge of the play area. */
  var edge by mutableStateOf(false)
  /** Overdrive (sprint) state line. */
  var sprint by mutableStateOf("")
  /** Tactical map (left menu button): the whole map with you, friends, seen enemies, pickups and the hill. */
  var mapOpen by mutableStateOf(false)
  /** Map marks in map units 0..1 (x right, y down = south). kind: 0 friend, 1 enemy pilot, 2 bot, 3 hill, 4 pickup. */
  var mapMarks by mutableStateOf(listOf<Blip>())
  /** You on the map: x, y in 0..1 and heading in degrees (0 = north/up). */
  var mapMe by mutableStateOf(Triple(0.5f, 0.5f, 0f))
}

private val Dim = com.mechbuilder.vr.ui.Ui.Dim

private fun zoneColor(p: Int): Color = when {
  p <= 0 -> Color(0xFF2A2F36)
  p < 30 -> Color(0xFFFF4D3D)
  p < 65 -> Color(0xFFFFC53D)
  else -> Color(0xFF4DE08A)
}

@Composable
private fun Bar(label: String, pct: Int, color: Color) {
  Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
    Row {
      Text(label, color = Dim, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      Text("$pct", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
    }
    com.mechbuilder.vr.ui.MeterBar(pct / 100f, color, 16.dp)
  }
}

@Composable
private fun Chip(label: String, pct: Int, w: Int = 108) {
  Box(Modifier.width(w.dp).height(42.dp).clip(RoundedCornerShape(10.dp)).background(androidx.compose.ui.graphics.Brush.verticalGradient(listOf(androidx.compose.ui.graphics.lerp(zoneColor(pct), Color.White, 0.18f), zoneColor(pct))))
      .border(1.dp, androidx.compose.ui.graphics.lerp(zoneColor(pct), Color.White, 0.4f), RoundedCornerShape(10.dp)), contentAlignment = Alignment.Center) {
    Text(label, color = if (pct <= 0) Color(0xFF66707D) else Color.Black, fontSize = 18.sp, fontWeight = FontWeight.Black)
  }
}

/** The cockpit display: hull, shield, heat, a damage diagram of the mech, your score and the kill feed. */
@Composable
fun HudPanel() {
  Box(Modifier.fillMaxSize().then(Modifier.glass(22.dp)).padding(20.dp)) {
    if (GameState.resultTitle.isNotEmpty()) {
      Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(GameState.resultTitle, color = Color(0xFFFFC53D), fontSize = 48.sp, fontWeight = FontWeight.Black)
        GameState.resultLines.take(5).forEach { Text(it, color = Color.White, fontSize = 24.sp) }
        Text("Back to the hangar shortly", color = Dim, fontSize = 18.sp)
      }
      return@Box
    }
    if (HudState.respawn > 0 || HudState.banner.isNotEmpty()) {
      Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(HudState.banner.ifEmpty { "MECH DESTROYED" }, color = Color(0xFFFF5A4D), fontSize = 54.sp, fontWeight = FontWeight.Black)
        if (HudState.respawn > 0) Text("Redeploying in ${HudState.respawn}", color = Color.White, fontSize = 36.sp)
        Text("${HudState.kills} kills   ${HudState.deaths} deaths", color = Dim, fontSize = 26.sp)
      }
      return@Box
    }
    if (HudState.mapOpen) { TacticalMap(); return@Box }
    // hit markers on the four edges
    val a = HudState.hitFlash.coerceIn(0f, 1f)
    if (a > 0.02f) {
      val red = Color(1f, 0.2f, 0.15f, a)
      when (HudState.hitSide) {
        0 -> Box(Modifier.fillMaxWidth().height(10.dp).background(red).align(Alignment.TopCenter))
        2 -> Box(Modifier.fillMaxWidth().height(10.dp).background(red).align(Alignment.BottomCenter))
        3 -> Box(Modifier.width(10.dp).fillMaxHeight().background(red).align(Alignment.CenterStart))
        1 -> Box(Modifier.width(10.dp).fillMaxHeight().background(red).align(Alignment.CenterEnd))
      }
    }
    Column(Modifier.fillMaxSize()) {
    Row(Modifier.fillMaxWidth().padding(bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
      Text(HudState.top, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      if (HudState.coolant > 0) Text("COOLANT ${HudState.coolant}s  ", color = Color(0xFF4D9BFF), fontSize = 22.sp, fontWeight = FontWeight.Black)
      when (HudState.lock) {
        2 -> Text("◆ LOCKED", color = Color(0xFFFF4D3D), fontSize = 24.sp, fontWeight = FontWeight.Black)
        1 -> Text("◇ locking", color = Color(0xFFFFC53D), fontSize = 22.sp, fontWeight = FontWeight.Bold)
      }
    }
    if (HudState.zone.isNotEmpty()) Text(HudState.zone, color = Dim, fontSize = 18.sp, fontWeight = FontWeight.Bold)
    if (HudState.edge) Text("⚠ EDGE OF THE COMBAT AREA", color = Color(0xFFFFC53D), fontSize = 22.sp, fontWeight = FontWeight.Black)
    if (HudState.callout.isNotEmpty()) Text(HudState.callout, color = Color(0xFF4DE08A), fontSize = 26.sp, fontWeight = FontWeight.Black)
    if (HudState.missileWarn) Text("⚠ MISSILE LOCK — X for flares", color = Color(0xFFFF4D3D), fontSize = 24.sp, fontWeight = FontWeight.Black)
    Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(18.dp)) {
      Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Bar("HULL", HudState.hull, zoneColor(HudState.hull))
        Bar("SHIELD", HudState.shield, Color(0xFF29D9FF))
        Bar("HEAT", HudState.heat, if (HudState.heat > 80) Color(0xFFFF4D3D) else Color(0xFFFF9A2E))
        HudState.ammo.forEach { Text(it, color = if (it.contains("RELOAD")) Color(0xFFFFC53D) else Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold, maxLines = 1) }
      }
      Column(Modifier.weight(0.9f), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Chip("HEAD", HudState.head)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { Chip("L ARM", HudState.armL, 80); Chip("CORE", HudState.core, 80); Chip("R ARM", HudState.armR, 80) }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { Chip("LEGS", HudState.legs, 120); Chip("PACK", HudState.back, 120) }
        Text("${HudState.speed} m/s", color = Dim, fontSize = 18.sp)
        Text(HudState.dash, color = if (HudState.dash.endsWith("ready")) Color(0xFF4DE08A) else Dim, fontSize = 18.sp, fontWeight = FontWeight.Bold)
        Text(HudState.flares, color = if (HudState.flares.endsWith("ready")) Color(0xFF4DE08A) else Dim, fontSize = 18.sp, fontWeight = FontWeight.Bold)
        if (HudState.sprint.isNotEmpty()) Text(HudState.sprint, color = Color(0xFFFF9A2E), fontSize = 18.sp, fontWeight = FontWeight.Bold)
      }
      Radar(Modifier.width(150.dp).fillMaxHeight())
      Column(Modifier.weight(0.9f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("${HudState.kills} / ${HudState.deaths}", color = Color.White, fontSize = 40.sp, fontWeight = FontWeight.Black)
        Text("KILLS / DEATHS", color = Dim, fontSize = 16.sp)
        GameState.feed.takeLast(3).forEach { Text(it, color = Dim, fontSize = 16.sp, maxLines = 1) }
      }
    }
    }
  }
}

/** Top-down radar, 150 m out, up = where the mech faces. */
@Composable
private fun Radar(modifier: Modifier) {
  val blips = HudState.blips
  androidx.compose.foundation.Canvas(modifier.clip(RoundedCornerShape(75.dp)).background(Color(0xFF0E1A14))) {
    val c = androidx.compose.ui.geometry.Offset(size.width / 2, size.height / 2)
    val r = minOf(size.width, size.height) / 2 - 4f
    val ring = Color(0xFF2E5A40)
    drawCircle(ring, r, c, style = androidx.compose.ui.graphics.drawscope.Stroke(2f))
    drawCircle(ring, r * 0.5f, c, style = androidx.compose.ui.graphics.drawscope.Stroke(1.5f))
    drawLine(ring, androidx.compose.ui.geometry.Offset(c.x, c.y - r), androidx.compose.ui.geometry.Offset(c.x, c.y + r), 1.5f)
    drawLine(ring, androidx.compose.ui.geometry.Offset(c.x - r, c.y), androidx.compose.ui.geometry.Offset(c.x + r, c.y), 1.5f)
    // you: a small wedge pointing up
    val path = androidx.compose.ui.graphics.Path().apply { moveTo(c.x, c.y - 9f); lineTo(c.x - 6f, c.y + 6f); lineTo(c.x + 6f, c.y + 6f); close() }
    drawPath(path, Color.White)
    for (b in blips) {
      val col = when (b.kind) { 0 -> Color(0xFF4D9BFF); 1 -> Color(0xFFFF3B30); 2 -> Color(0xFFFF9A2E); else -> Color(0xFFFFE14D) }
      val p = androidx.compose.ui.geometry.Offset(c.x + b.x * r, c.y - b.y * r)
      if (b.kind == 3) drawCircle(col, 9f, p, style = androidx.compose.ui.graphics.drawscope.Stroke(3f)) else drawCircle(col, 6f, p)
    }
  }
}

/** Full-map view: the baked overhead map (assets/map/minimap.jpg) with live marks on top. North is up. */
@Composable
private fun TacticalMap() {
  val ctx = androidx.compose.ui.platform.LocalContext.current
  val img = androidx.compose.runtime.remember {
    runCatching { ctx.assets.open(DesertMap.def(DesertMap.current).minimap).use { android.graphics.BitmapFactory.decodeStream(it) }.asImageBitmap() }.getOrNull()
  }
  Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
    Box(Modifier.fillMaxHeight().aspectRatio(1f).clip(RoundedCornerShape(12.dp)).background(Color(0xFF1B1712))) {
      if (img != null) androidx.compose.foundation.Image(img, null, Modifier.fillMaxSize())
      androidx.compose.foundation.Canvas(Modifier.fillMaxSize()) {
        val w = size.width; val h = size.height
        for (b in HudState.mapMarks) {
          val p = androidx.compose.ui.geometry.Offset(b.x * w, b.y * h)
          when (b.kind) {
            0 -> drawCircle(Color(0xFF4D9BFF), 7f, p)
            1 -> drawCircle(Color(0xFFFF3B30), 7f, p)
            2 -> drawCircle(Color(0xFFFF9A2E), 6f, p)
            3 -> drawCircle(Color(0xFFFFE14D), 12f, p, style = androidx.compose.ui.graphics.drawscope.Stroke(3f))
            else -> drawRect(Color(0xFF4DE08A), androidx.compose.ui.geometry.Offset(p.x - 4f, p.y - 4f), androidx.compose.ui.geometry.Size(8f, 8f))
          }
        }
        val (mx, my, hd) = HudState.mapMe
        val c = androidx.compose.ui.geometry.Offset(mx * w, my * h)
        val a = Math.toRadians(hd.toDouble())
        val fx = kotlin.math.sin(a).toFloat(); val fy = -kotlin.math.cos(a).toFloat()
        val path = androidx.compose.ui.graphics.Path().apply {
          moveTo(c.x + fx * 13f, c.y + fy * 13f)
          lineTo(c.x - fx * 7f - fy * 7f, c.y - fy * 7f + fx * 7f)
          lineTo(c.x - fx * 7f + fy * 7f, c.y - fy * 7f - fx * 7f)
          close()
        }
        drawPath(path, Color.White)
        drawPath(path, Color.Black, style = androidx.compose.ui.graphics.drawscope.Stroke(2f))
      }
    }
    Column(Modifier.fillMaxHeight().weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
      Text("TACTICAL MAP", color = Color(0xFFFFC53D), fontSize = 26.sp, fontWeight = FontWeight.Black)
      Text(HudState.zone, color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
      Text(HudState.top, color = Dim, fontSize = 18.sp)
      Text("● you  ● friends  ● enemies (in radar range)  ■ pickups  ◯ hill", color = Dim, fontSize = 15.sp)
      Text("Left menu button closes the map", color = Dim, fontSize = 15.sp)
    }
  }
}
