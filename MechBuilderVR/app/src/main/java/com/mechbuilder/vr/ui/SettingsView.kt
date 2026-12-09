package com.mechbuilder.vr.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.sp
import androidx.compose.ui.unit.dp
import com.mechbuilder.vr.Settings

@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
private fun Setting(title: String, hint: String, content: @Composable () -> Unit) {
  Column(Modifier.fillMaxWidth().card(14.dp).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically) {
      Text(title, color = Ui.Text, fontSize = 26.sp, modifier = Modifier.weight(1f))
      Text(hint, color = Ui.Dim, fontSize = 19.sp)
    }
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { content() }
  }
}

/** Comfort and audio options. Shown in the main menu; every change is saved immediately. */
@Composable
fun SettingsView() {
  Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Heading("SETTINGS", Ui.Cyan, 36.sp)
    Setting("Snap turn", "right stick, degrees") {
      Settings.SNAP_CHOICES.forEach { d -> HoloChip("$d°", Ui.Cyan, on = Settings.snapTurnDeg == d, size = 24.sp) { Settings.chooseSnapTurn(d) } }
    }
    Setting("Turning in the mech", "right stick") {
      HoloChip("Smooth", Ui.Cyan, on = Settings.mechSmoothTurn, size = 24.sp) { Settings.chooseMechSmoothTurn(true) }
      HoloChip("Snap", Ui.Cyan, on = !Settings.mechSmoothTurn, size = 24.sp) { Settings.chooseMechSmoothTurn(false) }
    }
    Setting("Comfort vignette", "narrows your view while moving") {
      Settings.VIGNETTE_LABELS.forEachIndexed { i, l -> HoloChip(l, Ui.Cyan, on = Settings.vignette == i, size = 24.sp) { Settings.chooseVignette(i) } }
    }
    Setting("Controller rumble", "buttons, levers and weapon recoil") {
      Settings.HAPTIC_LABELS.forEachIndexed { i, l -> HoloChip(l, Ui.Cyan, on = Settings.haptics == i, size = 24.sp) { Settings.chooseHaptics(i) } }
    }
    Setting("Weather", "falling snow on Frost Rift") {
      HoloChip("On", Ui.Cyan, on = Settings.weather, size = 24.sp) { Settings.chooseWeather(true) }
      HoloChip("Off", Ui.Cyan, on = !Settings.weather, size = 24.sp) { Settings.chooseWeather(false) }
    }
    Setting("Volume", "master") {
      listOf(0f, 0.25f, 0.5f, 0.75f, 1f).forEach { v ->
        val on = kotlin.math.abs(Settings.volume - v) < 0.13f
        HoloChip("${(v * 100).toInt()}%", Ui.Cyan, on = on, size = 24.sp) { Settings.chooseVolume(v) }
      }
    }
  }
}
