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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.mechbuilder.vr.career.Contracts
import com.mechbuilder.vr.career.Medals

/** Today's three contracts and the medal wall. Shown from the main menu's CAREER button. */
@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
fun CareerView() {
  Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    Heading("CONTRACTS", Ui.Yellow, 36.sp)
    Text("Three new objectives every day. They pay out when the match ends.", color = Ui.Dim, fontSize = 20.sp)
    for (i in 0 until 3) {
      val c = Contracts.contracts.getOrNull(i) ?: continue
      val done = Contracts.done.getOrElse(i) { false }
      val p = Contracts.progress.getOrElse(i) { 0 }
      Column(Modifier.fillMaxWidth().card(14.dp, selected = done, accent = Ui.Good).padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
          Text(c.title.uppercase(), color = if (done) Ui.Good else Ui.Yellow, fontSize = 22.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp, modifier = Modifier.weight(1f))
          Text(if (done) "DONE" else "${c.credits} cr  ·  ${c.xp} XP", color = if (done) Ui.Good else Ui.Text, fontSize = 20.sp, fontWeight = FontWeight.Bold)
        }
        Text(c.text, color = Ui.Text, fontSize = 22.sp)
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
          MeterBar(p.toFloat() / c.goal, if (done) Ui.Good else Ui.Yellow, 12.dp, Modifier.weight(1f))
          Text("$p / ${c.goal}", color = Ui.Dim, fontSize = 20.sp)
        }
      }
    }
    Heading("MEDALS  ${Medals.earned.size} / ${Medals.ALL.size}", Ui.Cyan, 28.sp, Modifier.padding(top = 6.dp))
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
      Medals.ALL.forEach { m ->
        val got = m.id in Medals.earned
        Column(Modifier.card(12.dp, selected = got, accent = Ui.Cyan).padding(horizontal = 14.dp, vertical = 8.dp)) {
          Text(m.name, color = if (got) Ui.Cyan else Ui.Dim, fontSize = 20.sp, fontWeight = FontWeight.Black)
          Text(if (got) "earned" else m.hint, color = Ui.Dim, fontSize = 15.sp)
        }
      }
    }
  }
}
