@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.mechbuilder.vr.mech

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.BorderStroke
import com.mechbuilder.vr.script.ScriptExamples

private val Card = Color(0xFF222934)
private val FieldBg = Color(0xFF0B0E13)
private val Hot = Color(0xFFF87010)
private val Cyan = Color(0xFF29D9FF)
private val Dim = Color(0xFF8FA0B5)
private val Bad = Color(0xFFFF5A4D)
private val Warn = Color(0xFFFFC53D)
private val Good = Color(0xFF5BE38A)

@Composable
private fun Chip(text: String, on: Boolean = false, onClick: () -> Unit) {
  Text(
      text, color = if (on) Color.Black else Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold,
      modifier = Modifier.clip(RoundedCornerShape(10.dp)).background(if (on) Cyan else Card).clickable(onClick = onClick).padding(horizontal = 11.dp, vertical = 7.dp),
  )
}

@Composable
private fun TextBox(value: String, modifier: Modifier = Modifier, mono: Boolean = false, singleLine: Boolean = true, onChange: (String) -> Unit) {
  BasicTextField(
      value = value,
      onValueChange = onChange,
      singleLine = singleLine,
      textStyle = TextStyle(color = Color.White, fontSize = if (mono) 17.sp else 18.sp, fontFamily = if (mono) FontFamily.Monospace else FontFamily.Default),
      cursorBrush = SolidColor(Cyan),
      modifier = modifier.clip(RoundedCornerShape(10.dp)).background(FieldBg).border(BorderStroke(1.dp, Color(0xFF3A4452)), RoundedCornerShape(10.dp)).padding(10.dp),
  )
}

private fun colourOf(name: String) = when (name) {
  "red" -> Color(0xFFE5251F); "green" -> Color(0xFF26CC40); "yellow" -> Color(0xFFFACC1A); "blue" -> Color(0xFF2673F2); else -> Color(0xFFEBEBEB)
}

// ================================================================================== controls

@Composable
fun ControlsView() {
  val bp = BayState.blueprint
  Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text("CONTROLS", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      if (BayState.inCockpit) Pill(if (BayState.moveControls) "Move mode: ON" else "Move mode: off", BayState.moveControls) { BayState.moveControls = !BayState.moveControls }
    }
    Text(
        if (BayState.inCockpit) "Close this panel with Y, then use controls with your hands. In Move mode, squeeze the grip next to a control to carry it, let go to place it."
        else "Add as many controls as you like. Enter the cockpit to place and test them.",
        color = Dim, fontSize = 16.sp,
    )
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      ControlType.values().forEach { t -> Chip("+ ${t.label}") { BayState.addControl(t) } }
    }
    Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
      LazyColumn(Modifier.width(250.dp).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        items(bp.controls, key = { it.id }) { c ->
          val on = c.id == BayState.selectedControl
          Row(
              Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(if (on) Hot else Card).clickable { BayState.selectedControl = c.id }.padding(horizontal = 10.dp, vertical = 8.dp),
              verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
          ) {
            Box(Modifier.size(14.dp).clip(RoundedCornerShape(7.dp)).background(colourOf(c.color)))
            Column {
              Text(c.id, color = if (on) Color.Black else Color.White, fontSize = 17.sp, fontWeight = FontWeight.Bold)
              Text(c.type.label, color = if (on) Color.Black else Dim, fontSize = 13.sp)
            }
          }
        }
      }
      val sel = bp.control(BayState.selectedControl)
      Column(Modifier.weight(1f).fillMaxHeight().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (sel == null) Text(if (bp.controls.isEmpty()) "No controls yet. Add one above." else "Pick a control to edit it.", color = Dim, fontSize = 18.sp)
        else ControlEditor(sel)
      }
    }
  }
}

@Composable
private fun ControlEditor(c: ControlDef) {
  var nameText by remember(c.id) { mutableStateOf(c.id) }
  var bindText by remember(c.id, c.bind) { mutableStateOf(c.bind) }
  Text("${c.type.label}: ${c.type.hint}", color = Dim, fontSize = 16.sp)
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    Text("Name", color = Color.White, fontSize = 17.sp, modifier = Modifier.width(60.dp))
    TextBox(nameText, Modifier.width(210.dp)) { nameText = it }
    Pill("Set") { BayState.renameControl(c.id, nameText) }
  }
  if (c.type.output) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
      Text("Shows", color = Color.White, fontSize = 17.sp, modifier = Modifier.width(60.dp))
      TextBox(bindText, Modifier.width(210.dp)) { bindText = it }
      Pill("Link") { BayState.updateControl(c.copy(bind = ControlDef.cleanId(bindText).let { if (bindText.isBlank()) "" else it })) }
    }
    val names = (BrainState.assigned + BrainNames.SENSORS).distinct()
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      names.take(18).forEach { n -> Chip(n, n == c.bind) { bindText = n; BayState.updateControl(c.copy(bind = n)) } }
    }
    if (c.type == ControlType.SCREEN) {
      Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Full at", color = Color.White, fontSize = 17.sp, modifier = Modifier.width(70.dp))
        Pill("−") { BayState.updateControl(c.copy(max = (c.max - 10f).coerceAtLeast(1f))) }
        Text("%.0f".format(c.max), color = Cyan, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(70.dp))
        Pill("+") { BayState.updateControl(c.copy(max = c.max + 10f)) }
      }
    }
  } else {
    val vars = c.variables.joinToString(", ")
    Text("Script variable: $vars", color = Good, fontSize = 17.sp)
  }
  if (c.type == ControlType.BUTTON) Pill(if (c.latch) "Latching: each press flips it" else "Momentary: on while held", c.latch) { BayState.updateControl(c.copy(latch = !c.latch)) }
  if (c.type != ControlType.DIAL && c.type != ControlType.SLIDER && c.type != ControlType.STICK && c.type != ControlType.LEVER && c.type != ControlType.PEDAL && c.type != ControlType.SWITCH) {
    Text("COLOUR", color = Dim, fontSize = 14.sp)
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
      CONTROL_COLORS.forEach { name ->
        Box(
            Modifier.size(44.dp).clip(RoundedCornerShape(10.dp)).background(colourOf(name))
                .border(BorderStroke(if (name == c.color) 4.dp else 1.dp, if (name == c.color) Color.White else Color(0xFF3A4452)), RoundedCornerShape(10.dp))
                .clickable { BayState.updateControl(c.copy(color = name)) },
        )
      }
    }
  }
  Text("PLACEMENT (relative to your seat)", color = Dim, fontSize = 14.sp)
  NudgeRow("Left / right", "%.2f m".format(c.pos.x)) { d -> BayState.nudgeControl(c.id, d * 0.02f, 0f, 0f) }
  NudgeRow("Up / down", "%.2f m".format(c.pos.y)) { d -> BayState.nudgeControl(c.id, 0f, d * 0.02f, 0f) }
  NudgeRow("Near / far", "%.2f m".format(c.pos.z)) { d -> BayState.nudgeControl(c.id, 0f, 0f, d * 0.02f) }
  NudgeRow("Tilt", "%.0f°".format(c.rot.x)) { d -> BayState.nudgeControl(c.id, 0f, 0f, 0f, dPitch = d * 15f) }
  NudgeRow("Turn", "%.0f°".format(c.rot.y)) { d -> BayState.nudgeControl(c.id, 0f, 0f, 0f, dYaw = d * 15f) }
  Pill("Delete this control") { BayState.deleteControl(c.id) }
}

@Composable
private fun NudgeRow(label: String, value: String, onNudge: (Int) -> Unit) {
  Row(Modifier.fillMaxWidth().height(44.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
    Text(label, color = Color.White, fontSize = 17.sp, modifier = Modifier.width(120.dp))
    Pill("−") { onNudge(-1) }
    Text(value, color = Cyan, fontSize = 19.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(90.dp))
    Pill("+") { onNudge(1) }
  }
}

// ================================================================================== logic

private val EVENTS = listOf("press" to "is pressed", "release" to "is released", "change" to "changes")
private val ACTIONS = listOf("fire(LEFT)", "fire(RIGHT)", "fire(ALL)", "set variable to 1", "set variable to 0", "flip variable", "say message")

@Composable
fun LogicView() {
  val bp = BayState.blueprint
  var ctl by remember { mutableStateOf("") }
  var event by remember { mutableStateOf("press") }
  var action by remember { mutableStateOf(ACTIONS[0]) }
  var varName by remember { mutableStateOf("flag") }
  Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text("LOGIC", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      Text(
          if (BrainState.scriptError.isNotEmpty()) "Has an error" else if (BrainState.running) "Running" else "Stopped",
          color = if (BrainState.scriptError.isNotEmpty()) Bad else Good, fontSize = 17.sp, fontWeight = FontWeight.Bold,
      )
    }
    Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
      // ---- left: the code ----
      Column(Modifier.weight(1.25f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Box(Modifier.fillMaxWidth().weight(1f)) {
          TextBox(bp.script, Modifier.fillMaxSize().verticalScroll(rememberScrollState()), mono = true, singleLine = false) { BayState.setScript(it) }
        }
        if (BrainState.scriptError.isNotEmpty()) Text("✖ ${BrainState.scriptError}", color = Bad, fontSize = 17.sp)
        BrainState.runtimeErrors.takeLast(2).forEach { Text("✖ $it", color = Bad, fontSize = 15.sp) }
        BrainState.warnings.take(3).forEach { Text("! $it", color = Warn, fontSize = 15.sp) }
        if (BrainState.log.isNotEmpty()) Text(BrainState.log.takeLast(3).joinToString("\n") { "> $it" }, color = Good, fontSize = 15.sp, fontFamily = FontFamily.Monospace)
      }
      // ---- right: helpers ----
      Column(Modifier.weight(1f).fillMaxHeight().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("ADD A RULE", color = Dim, fontSize = 14.sp)
        val inputs = bp.controls.filter { !it.type.output }
        Text("When", color = Color.White, fontSize = 16.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          inputs.forEach { c -> Chip(c.id, c.id == ctl) { ctl = c.id } }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) { EVENTS.forEach { (id, label) -> Chip(label, id == event) { event = id } } }
        Text("do", color = Color.White, fontSize = 16.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          ACTIONS.forEach { a -> Chip(a, a == action) { action = a } }
        }
        if (action.contains("variable") || action == "say message") TextBox(varName, Modifier.width(240.dp)) { varName = it }
        Pill("Add rule", true) {
          val target = ctl.ifBlank { inputs.firstOrNull()?.id ?: "button1" }
          val v = ControlDef.cleanId(varName)
          val body = when (action) {
            "set variable to 1" -> "$v = 1"
            "set variable to 0" -> "$v = 0"
            "flip variable" -> "toggle($v)"
            "say message" -> "say(\"${varName.replace("\"", "")}\")"
            else -> action
          }
          BayState.appendToScript("on $event $target { $body }")
        }
        Text("EXAMPLES (tap to add)", color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          ScriptExamples.ALL.forEach { ex -> Chip(ex.title) { BayState.appendToScript(ex.code) } }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
          Pill("Starter script") { BayState.setScript(ControlDefaults.DEFAULT_SCRIPT) }
          Pill("Clear") { BayState.setScript("") }
        }
        Text("LIVE VARIABLES", color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
        if (BrainState.vars.isEmpty()) Text("none yet", color = Dim, fontSize = 15.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          BrainState.vars.forEach { (k, v) -> Text("$k = $v", color = Color.White, fontSize = 14.sp, modifier = Modifier.clip(RoundedCornerShape(8.dp)).background(Card).padding(horizontal = 8.dp, vertical = 4.dp)) }
        }
      }
    }
  }
}
