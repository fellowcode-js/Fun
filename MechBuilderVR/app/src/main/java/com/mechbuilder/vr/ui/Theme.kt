package com.mechbuilder.vr.ui

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.hoverable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsHoveredAsState
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** One look for every panel in the game: dark glass, cyan edge light, orange for the main action. */
object Ui {
  val Bg0 = Color(0xF2070A0F)
  val Bg1 = Color(0xF2101826)
  val Panel = Color(0xFF111A26)
  val Card = Color(0xFF182230)
  val CardHi = Color(0xFF213046)
  val Line = Color(0xFF2A3A50)
  val Text = Color(0xFFE9EFF7)
  val Dim = Color(0xFF8C9DB3)
  val Hot = Color(0xFFFF7A1A)
  val Cyan = Color(0xFF2EDBFF)
  val Yellow = Color(0xFFFACC1A)
  val Good = Color(0xFF4BE38A)
  val Warn = Color(0xFFFFC53D)
  val Bad = Color(0xFFFF5A4D)
  /** Buttons in this colour are drawn as dark secondary buttons instead of filled ones. */
  val Neutral = Color(0xFF39414D)
  val Disabled = Color(0xFF2A313B)
}

/** The outer frame of a panel. */
fun Modifier.glass(corner: Dp = 28.dp): Modifier {
  val shape = RoundedCornerShape(corner)
  return this.clip(shape)
      .background(Brush.verticalGradient(listOf(Ui.Bg1, Ui.Bg0)))
      .border(BorderStroke(2.dp, Brush.verticalGradient(listOf(Ui.Cyan.copy(alpha = 0.65f), Ui.Cyan.copy(alpha = 0.05f)))), shape)
}

/** A sunken area inside a panel (lists, stats, editors). */
fun Modifier.inset(corner: Dp = 20.dp): Modifier {
  val shape = RoundedCornerShape(corner)
  return this.clip(shape).background(Ui.Panel).border(BorderStroke(1.dp, Ui.Line), shape)
}

/** A row or card inside an inset. */
fun Modifier.card(corner: Dp = 14.dp, selected: Boolean = false, accent: Color = Ui.Hot): Modifier {
  val shape = RoundedCornerShape(corner)
  return this.clip(shape)
      .background(Brush.verticalGradient(listOf(if (selected) Ui.CardHi else Ui.Card, Ui.Card)))
      .border(BorderStroke(if (selected) 2.dp else 1.dp, if (selected) accent else Ui.Line), shape)
}

private class Press(val hovered: Boolean, val pressed: Boolean)

@Composable
private fun pressState(source: MutableInteractionSource): Press {
  val h by source.collectIsHoveredAsState()
  val p by source.collectIsPressedAsState()
  return Press(h, p)
}

/** Big filled button (main actions). [Ui.Neutral] gives a dark secondary button. */
@Composable
fun HoloButton(
    text: String,
    color: Color = Ui.Hot,
    enabled: Boolean = true,
    modifier: Modifier = Modifier.fillMaxWidth(),
    height: Dp = 96.dp,
    size: TextUnit = 32.sp,
    onClick: () -> Unit,
) {
  val src = remember { MutableInteractionSource() }
  val st = pressState(src)
  val neutral = color == Ui.Neutral
  val base = when { !enabled -> Ui.Disabled; neutral -> Ui.Card; else -> color }
  val fill by animateColorAsState(
      when {
        !enabled -> base
        st.pressed -> lerp(base, Color.Black, 0.25f)
        st.hovered -> lerp(base, Color.White, if (neutral) 0.08f else 0.18f)
        else -> base
      }, tween(90), label = "fill")
  val s by animateFloatAsState(if (st.pressed && enabled) 0.97f else if (st.hovered && enabled) 1.015f else 1f, tween(90), label = "scale")
  val shape = RoundedCornerShape(18.dp)
  val edge = when { !enabled -> Ui.Line; st.hovered -> Color.White.copy(alpha = 0.85f); neutral -> Ui.Line; else -> lerp(base, Color.White, 0.35f) }
  Box(
      modifier.height(height).scale(s).clip(shape)
          .background(Brush.verticalGradient(listOf(lerp(fill, Color.White, if (neutral) 0.04f else 0.14f), fill)))
          .border(BorderStroke(if (st.hovered && enabled) 3.dp else 1.5.dp, edge), shape)
          .hoverable(src, enabled)
          .clickable(interactionSource = src, indication = null, enabled = enabled, onClick = onClick),
      contentAlignment = Alignment.Center,
  ) {
    Text(
        text, fontSize = size, fontWeight = FontWeight.Black, letterSpacing = (size.value * 0.04f).sp,
        color = when { !enabled -> Ui.Dim; neutral -> Ui.Text; else -> Color.Black },
    )
  }
}

/** Small button / toggle. [on] = selected look; [color] is the filled colour when selected. */
@Composable
fun HoloChip(
    text: String,
    color: Color = Ui.Cyan,
    on: Boolean = true,
    enabled: Boolean = true,
    size: TextUnit = 24.sp,
    modifier: Modifier = Modifier,
    onClick: () -> Unit,
) {
  val src = remember { MutableInteractionSource() }
  val st = pressState(src)
  val filled = on && enabled && color != Ui.Neutral
  val base = when { !enabled -> Ui.Disabled; filled -> color; else -> Ui.Card }
  val fill by animateColorAsState(
      when {
        !enabled -> base
        st.pressed -> lerp(base, Color.Black, 0.25f)
        st.hovered -> lerp(base, Color.White, if (filled) 0.2f else 0.1f)
        else -> base
      }, tween(90), label = "chip")
  val shape = RoundedCornerShape(12.dp)
  Box(
      modifier.clip(shape).background(fill)
          .border(BorderStroke(if (st.hovered && enabled) 2.dp else 1.dp, if (st.hovered && enabled) Color.White.copy(alpha = 0.8f) else if (filled) lerp(color, Color.White, 0.3f) else Ui.Line), shape)
          .hoverable(src, enabled)
          .clickable(interactionSource = src, indication = null, enabled = enabled, onClick = onClick)
          .padding(horizontal = (size.value * 0.8f).dp, vertical = (size.value * 0.42f).dp),
      contentAlignment = Alignment.Center,
  ) {
    Text(text, fontSize = size, fontWeight = FontWeight.Bold, color = when { !enabled -> Ui.Dim; filled -> Color.Black; else -> Ui.Text })
  }
}

/** Menu tab (mech bay slot list): selected tab has an orange edge bar. */
@Composable
fun HoloTab(label: String, on: Boolean, hint: String = "", height: Dp = 48.dp, size: TextUnit = 20.sp, onClick: () -> Unit) {
  val src = remember { MutableInteractionSource() }
  val st = pressState(src)
  val bg by animateColorAsState(if (on) Ui.CardHi else if (st.hovered) Ui.Card else Color.Transparent, tween(90), label = "tab")
  val shape = RoundedCornerShape(12.dp)
  Row(
      Modifier.fillMaxWidth().height(height).clip(shape).background(bg)
          .border(BorderStroke(1.dp, if (on) Ui.Hot.copy(alpha = 0.7f) else if (st.hovered) Ui.Line else Color.Transparent), shape)
          .hoverable(src).clickable(interactionSource = src, indication = null, onClick = onClick),
      verticalAlignment = Alignment.CenterVertically,
  ) {
    Box(Modifier.width(5.dp).height(height * 0.6f).clip(RoundedCornerShape(3.dp)).background(if (on) Ui.Hot else Color.Transparent))
    Text(label, color = if (on) Ui.Text else Ui.Text.copy(alpha = 0.85f), fontSize = size, fontWeight = if (on) FontWeight.Black else FontWeight.SemiBold,
        modifier = Modifier.weight(1f).padding(start = 12.dp))
    if (hint.isNotEmpty()) Text(hint, color = if (on) Ui.Hot else Ui.Dim, fontSize = size * 0.75f, modifier = Modifier.padding(end = 14.dp))
  }
}

/** Section heading with an accent underline. */
@Composable
fun Heading(text: String, color: Color = Ui.Cyan, size: TextUnit = 22.sp, modifier: Modifier = Modifier) {
  Column(modifier) {
    Text(text, color = color, fontSize = size, fontWeight = FontWeight.Black, letterSpacing = (size.value * 0.06f).sp)
    Box(Modifier.padding(top = (size.value * 0.18f).dp).width((size.value * 2.6f).dp).height((size.value * 0.14f).dp.coerceAtLeast(2.dp))
        .clip(RoundedCornerShape(2.dp)).background(Brush.horizontalGradient(listOf(color, color.copy(alpha = 0f)))))
  }
}

/** Small caps label above a group. */
@Composable
fun Label(text: String, size: TextUnit = 16.sp, modifier: Modifier = Modifier) {
  Text(text.uppercase(), color = Ui.Dim, fontSize = size, fontWeight = FontWeight.Bold, letterSpacing = (size.value * 0.12f).sp, modifier = modifier)
}

/** A thin progress bar with a bright leading edge. */
@Composable
fun MeterBar(frac: Float, color: Color, height: Dp = 10.dp, modifier: Modifier = Modifier.fillMaxWidth()) {
  val f by animateFloatAsState(frac.coerceIn(0f, 1f), tween(250), label = "meter")
  Box(modifier.height(height).clip(RoundedCornerShape(height / 2)).background(Ui.Card)) {
    if (f > 0f) Box(Modifier.fillMaxWidth(f).height(height).clip(RoundedCornerShape(height / 2))
        .background(Brush.horizontalGradient(listOf(color.copy(alpha = 0.55f), color))))
  }
}
