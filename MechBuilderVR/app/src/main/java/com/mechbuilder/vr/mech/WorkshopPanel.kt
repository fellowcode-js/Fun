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
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Card = Color(0xFF222934)
private val Hot = Color(0xFFF87010)
private val Cyan = Color(0xFF29D9FF)
private val Dim = Color(0xFF8FA0B5)
private val Warn = Color(0xFFFFC53D)

/** The part builder. With no draft it lists your parts and offers "new"; with a draft it is the shape editor. */
@Composable
fun WorkshopView() {
  val ctx = LocalContext.current
  val d = Workshop.draft
  if (d == null) Library(ctx) else Editor(ctx, d)
}

@Composable
private fun Library(ctx: android.content.Context) {
  Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Text("WORKSHOP", color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    Text("Build a new part from boxes, cylinders, wedges and more. It shows up in the bay like any other part.", color = Dim, fontSize = 17.sp)
    Text("NEW PART", color = Dim, fontSize = 14.sp)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
      Workshop.CATEGORIES.forEach { (id, label) -> Pill(label) { Workshop.newPart(id) } }
    }
    Text("YOUR PARTS", color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
      itemsIndexed(Workshop.customs) { _, p ->
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Card).padding(12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
          Column(Modifier.weight(1f)) {
            Text(p.name, color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Text("${Workshop.CATEGORIES.firstOrNull { it.first == p.category }?.second ?: p.category}  ·  ${p.shapes.size} shapes", color = Dim, fontSize = 15.sp)
          }
          Pill("Edit") { Workshop.edit(p) }
          Pill("Delete") { Workshop.delete(ctx, p.id) }
        }
      }
      if (Workshop.customs.isEmpty()) item { Text("Nothing yet.", color = Dim, fontSize = 17.sp) }
    }
  }
}

@Composable
private fun Editor(ctx: android.content.Context, d: CustomPartData) {
  Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text(d.name, color = Cyan, fontSize = 22.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
      Pill("Save", true) { Workshop.save(ctx) }
      Pill("Close") { Workshop.close() }
    }
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      Pill("Rename") { Workshop.cycleName() }
      Pill("◀ Undo", Workshop.canUndo) { Workshop.undo() }
      Pill("Redo ▶", Workshop.canRedo) { Workshop.redo() }
      Pill("‹ Prev shape") { Workshop.selectStep(-1) }
      Pill("Next shape ›") { Workshop.selectStep(1) }
      if (d.category == "weapon") Pill("Fire: ${d.fire}") { Workshop.cycleFire() }
    }
    if (Workshop.note.isNotEmpty()) Text(Workshop.note, color = Warn, fontSize = 16.sp)
    Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
      // left: the shape list and the add buttons
      Column(Modifier.width(250.dp).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("ADD SHAPE", color = Dim, fontSize = 14.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          ShapeType.values().forEach { t -> SmallPill(t.label) { Workshop.addShape(t) } }
        }
        Text("SHAPES (${d.shapes.size})", color = Dim, fontSize = 14.sp, modifier = Modifier.padding(top = 4.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(5.dp)) {
          itemsIndexed(d.shapes) { i, s ->
            val on = i == Workshop.selected
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(if (on) Hot else Card).clickable { Workshop.select(i) }.padding(horizontal = 10.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
              Box(Modifier.size(16.dp).clip(RoundedCornerShape(4.dp)).background(Color(s.layer.argb)))
              Text("${i + 1}. ${s.type.label}", color = if (on) Color.Black else Color.White, fontSize = 17.sp)
            }
          }
        }
      }
      // right: edit the selected shape
      Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (Workshop.selected !in d.shapes.indices) {
          Text(if (d.shapes.isEmpty()) "Add a shape to start. Parts are built on the right side; left slots mirror them." else "Pick a shape to edit it.", color = Dim, fontSize = 18.sp)
          return@Column
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
          Pill("Shape", !Workshop.linkMode) { Workshop.linkMode = false }
          Pill(if (d.shapes[Workshop.selected].animated) "Link to script ●" else "Link to script", Workshop.linkMode) { Workshop.linkMode = true }
        }
        if (Workshop.linkMode) { LinkView(d.shapes[Workshop.selected]); return@Column }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
          Text("STEP", color = Dim, fontSize = 14.sp)
          for (i in Workshop.MOVE_STEPS.indices) {
            SmallPill("${(Workshop.MOVE_STEPS[i] * 100).toInt()}cm/${Workshop.ANGLE_STEPS[i].toInt()}°", Workshop.step == i) { Workshop.step = i }
          }
          Pill(if (Workshop.symmetry) "Symmetry: on" else "Symmetry: off", Workshop.symmetry) { Workshop.symmetry = !Workshop.symmetry }
          Pill(if (Workshop.allMode) "Editing: whole part" else "Editing: one shape", Workshop.allMode) { Workshop.allMode = !Workshop.allMode }
        }
        Field.values().forEach { f -> FieldRow(f) }
        Text("COLOUR", color = Dim, fontSize = 14.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
          val cur = d.shapes[Workshop.selected].layer
          PaintLayer.values().forEach { l ->
            Box(
                Modifier.size(46.dp).clip(RoundedCornerShape(10.dp)).background(Color(l.argb))
                    .border(BorderStroke(if (l == cur) 4.dp else 1.dp, if (l == cur) Color.White else Color(0xFF3A4452)), RoundedCornerShape(10.dp))
                    .clickable { Workshop.setLayer(l) },
            )
          }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
          Pill("Duplicate") { Workshop.duplicate() }
          Pill("Mirror copy") { Workshop.mirrorCopy() }
          Pill("Snap") { Workshop.snap() }
          Pill("Delete") { Workshop.delete() }
        }
      }
    }
  }
}

@Composable
private fun SmallPill(text: String, on: Boolean = false, onClick: () -> Unit) {
  Text(
      text, color = if (on) Color.Black else Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold,
      modifier = Modifier.clip(RoundedCornerShape(10.dp)).background(if (on) Cyan else Card).clickable(onClick = onClick).padding(horizontal = 11.dp, vertical = 7.dp),
  )
}

@Composable
private fun FieldRow(f: Field) {
  val isAngle = f.name.startsWith("ROT")
  val v = Workshop.value(f)
  val text = if (isAngle) "%.0f°".format(v) else "%.2f m".format(v)
  Row(Modifier.fillMaxWidth().height(46.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
    Text(f.label, color = Color.White, fontSize = 18.sp, modifier = Modifier.width(110.dp))
    Pill("−") { Workshop.nudge(f, -1) }
    Text(text, color = Cyan, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(110.dp))
    Pill("+") { Workshop.nudge(f, 1) }
  }
}

/** Makes the selected shape follow a script variable: slide, swing, spin, grow or appear. */
@Composable
private fun LinkView(s: Shape) {
  var typed by remember(Workshop.selected) { mutableStateOf(s.chan) }
  Text("Make this shape move when a script variable changes. Set the variable in the Logic tab, for example  always { flap = throttle }.", color = Dim, fontSize = 16.sp)
  Text("WHAT IT DOES", color = Dim, fontSize = 14.sp)
  FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Act.values().forEach { a -> SmallPill(a.label, s.act == a) { Workshop.setAct(a) } }
  }
  Text("FOLLOWS VARIABLE", color = Dim, fontSize = 14.sp)
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    BasicTextField(
        value = typed, onValueChange = { typed = it }, singleLine = true,
        textStyle = TextStyle(color = Color.White, fontSize = 18.sp), cursorBrush = SolidColor(Cyan),
        modifier = Modifier.width(220.dp).clip(RoundedCornerShape(10.dp)).background(Color(0xFF0B0E13)).padding(10.dp),
    )
    Pill("Link", true) { Workshop.setChannel(typed) }
    Pill("Unlink") { typed = ""; Workshop.setChannel("") }
  }
  FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
    BrainState.assigned.take(16).forEach { n -> SmallPill(n, s.chan == n) { typed = n; Workshop.setChannel(n) } }
  }
  if (s.chan.isNotEmpty()) Text("Linked to  ${s.chan}", color = Cyan, fontSize = 18.sp, fontWeight = FontWeight.Bold)
  if (s.act != Act.NONE && s.act != Act.SHOW && s.act != Act.HIDE) {
    Row(Modifier.fillMaxWidth().height(46.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
      Text("Amount", color = Color.White, fontSize = 18.sp, modifier = Modifier.width(90.dp))
      Pill("−") { Workshop.nudgeAmount(-1) }
      Text("%.2f %s".format(s.amount, Workshop.amountUnit(s.act)), color = Cyan, fontSize = 18.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(190.dp))
      Pill("+") { Workshop.nudgeAmount(1) }
    }
  }
  if (s.act == Act.TURN_X || s.act == Act.TURN_Y || s.act == Act.TURN_Z) {
    Text("HINGE POINT (from the shape's centre; swings pivot here)", color = Dim, fontSize = 14.sp)
    listOf("Hinge X" to 0, "Hinge Y" to 1, "Hinge Z" to 2).forEach { (label, axis) ->
      val v = when (axis) { 0 -> s.pivot.x; 1 -> s.pivot.y; else -> s.pivot.z }
      Row(Modifier.fillMaxWidth().height(42.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(label, color = Color.White, fontSize = 17.sp, modifier = Modifier.width(90.dp))
        Pill("−") { Workshop.nudgePivot(axis, -1) }
        Text("%.2f m".format(v), color = Cyan, fontSize = 18.sp, fontWeight = FontWeight.Bold, modifier = Modifier.width(90.dp))
        Pill("+") { Workshop.nudgePivot(axis, 1) }
      }
    }
  }
}
