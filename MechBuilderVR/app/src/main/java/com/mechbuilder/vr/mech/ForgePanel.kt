@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.mechbuilder.vr.mech

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.mechbuilder.vr.combat.AmmoType

private val FCard = Color(0xFF222934)
private val FHot = Color(0xFFF87010)
private val FCyan = Color(0xFF29D9FF)
private val FDim = Color(0xFF8FA0B5)
private val FGood = Color(0xFF5BE38A)

@Composable
private fun FPill(text: String, on: Boolean = false, color: Color = FCyan, onClick: () -> Unit) {
  Text(
      text, color = if (on) Color.Black else Color.White, fontSize = 16.sp, fontWeight = FontWeight.Bold,
      modifier = Modifier.clip(RoundedCornerShape(10.dp)).background(if (on) color else FCard).clickable(onClick = onClick).padding(horizontal = 12.dp, vertical = 8.dp),
  )
}

@Composable
private fun Stat(k: String, v: String) {
  Row(Modifier.fillMaxWidth()) {
    Text(k, color = FDim, fontSize = 16.sp, modifier = Modifier.weight(1f))
    Text(v, color = Color.White, fontSize = 16.sp, fontWeight = FontWeight.Bold)
  }
}

/**
 * The Weapon Malyu page: pick a receiver, barrel, magazine, muzzle device, sight and round type; the numbers update
 * as you go and the workbench shows the assembled gun. Save it and it appears in every weapon slot; equip it directly
 * to an arm or shoulder from here.
 */
@Composable
fun ForgeView() {
  val ctx = LocalContext.current
  val d = Forge.draft
  if (d == null) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
      Text("WEAPON MALYU", color = FHot, fontSize = 22.sp, fontWeight = FontWeight.Black)
      Text("Build your own gun from modules and choose its rounds. Malyu weapons show up in both arm weapon slots.", color = FDim, fontSize = 17.sp)
      FPill("+ New weapon", true, FHot) { Forge.newDesign() }
      if (Forge.designs.isEmpty()) Text("No Malyu weapons yet.", color = FDim, fontSize = 16.sp)
      Forge.designs.forEach { w ->
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(FCard).padding(12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
          Column(Modifier.weight(1f)) {
            Text(w.name, color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
            Text(Forge.toPart(w).desc, color = FDim, fontSize = 14.sp)
          }
          FPill("Edit") { Forge.edit(w) }
          FPill("Delete") { Forge.delete(ctx, w.id) }
        }
      }
    }
    return
  }
  val st = Forge.stats(d)
  val frame = Forge.frame(d.frame)
  val ammo = AmmoType.of(d.ammo)
  Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
    Column(Modifier.weight(1.4f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
      Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(d.name, color = FHot, fontSize = 22.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))
        FPill("Rename") { Forge.rename() }
        FPill("Save", true, FGood) { Forge.save(ctx) }
        FPill("Close") { Forge.close() }
      }
      for ((slot, title) in listOf("frame" to "RECEIVER", "barrel" to "BARREL", "mag" to "MAGAZINE", "muzzle" to "MUZZLE", "sight" to "SIGHT", "ammo" to "ROUNDS")) {
        val current = when (slot) { "frame" -> d.frame; "barrel" -> d.barrel; "mag" -> d.mag; "muzzle" -> d.muzzle; "sight" -> d.sight; else -> d.ammo }
        Text(title, color = FDim, fontSize = 14.sp)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
          Forge.options(slot).forEach { (id, label) -> FPill(label, id == current, if (slot == "ammo") FHot else FCyan) { Forge.set(slot, id) } }
        }
        Text(Forge.blurb(slot, current), color = FDim, fontSize = 13.sp)
      }
      if (Forge.note.isNotEmpty()) Text(Forge.note, color = FGood, fontSize = 15.sp)
    }
    Column(Modifier.width(300.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
      Text("STATS", color = FDim, fontSize = 14.sp)
      Stat("Type", frame.label)
      val pel = (st["pellets"] ?: 1f).toInt()
      Stat("Damage", "%.0f%s".format((st["damage"] ?: 0f) * ammo.damage, if (pel > 1) " ×$pel" else ""))
      Stat("Fire rate", "%.1f /s".format(st["rate"] ?: 0f))
      Stat("DPS", "%.0f".format(st["dps"] ?: 0f))
      Stat("Range", "%.0f m".format(st["range"] ?: 0f))
      Stat("Magazine", "${((st["mag"] ?: 1f) * ammo.magazine).toInt()}")
      Stat("Reload", "%.1f s".format(st["reload"] ?: 0f))
      Stat("Spread", "%.1f°".format(Math.toDegrees((st["spread"] ?: 0f).toDouble())))
      Stat("Heat / shot", "%.1f".format((st["heat"] ?: 0f) * ammo.heat))
      Stat("Mass", "%.1f t".format(st["mass"] ?: 0f))
      Stat("Power", "%.0f".format(st["power"] ?: 0f))
      if ((st["charge"] ?: 0f) > 0f) Stat("Charge", "%.1f s".format(st["charge"] ?: 0f))
      Text("EQUIP", color = FDim, fontSize = 14.sp)
      FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        FPill("Left arm") { Forge.equip(ctx, Slot.WEAPON_L) }
        FPill("Right arm") { Forge.equip(ctx, Slot.WEAPON_R) }
        FPill("Both arms") { Forge.equip(ctx, Slot.WEAPON_L); Forge.equip(ctx, Slot.WEAPON_R) }
      }
      Text("Arms need an arm part fitted to hold a weapon.", color = FDim, fontSize = 13.sp)
    }
  }
}
