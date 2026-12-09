package com.mechbuilder.vr.qa

import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.combat.BotManager
import com.mechbuilder.vr.combat.BotPresets
import com.mechbuilder.vr.combat.BotSkill
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Obstacles
import com.mechbuilder.vr.combat.Teams
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.mech.Combat
import com.mechbuilder.vr.mech.Ground
import com.mechbuilder.vr.mech.BayState
import com.mechbuilder.vr.mech.MechAssembler
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.MechBrain
import com.mechbuilder.vr.mech.PartCatalog
import com.mechbuilder.vr.mech.Shooter
import com.mechbuilder.vr.mech.Slot
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import io.mockk.mockk
import org.junit.After
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import kotlin.math.abs

/** Bot against bot in an empty arena, and every weapon against a training dummy: the balance and "does it work at all" checks. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class QaBalanceTest {
  private val ctx get() = ApplicationProvider.getApplicationContext<android.content.Context>()
  @Before fun up() { Qa.reset(); PartCatalog.load(ctx); com.mechbuilder.vr.fx.Sfx.init(ctx); FakeEcs.install(); Obstacles.clear(); Ground.sampler = null; CombatWorld.clear(); Combat.shots.clear() }
  @After fun down() { FakeEcs.uninstall(); io.mockk.unmockkAll(); Qa.write("qa-balance.json") }

  @Test fun botLeague() {
    val sos = mockk<com.meta.spatial.toolkit.SceneObjectSystem>(relaxed = true)
    val n = BotPresets.ALL.size
    val wins = IntArray(n); val games = IntArray(n); var draws = 0; var played = 0
    val lines = ArrayList<String>()
    for (a in 0 until n) for (b in a until n) for (swap in 0..1) {
      if (a == b && swap == 1) continue
      CombatWorld.clear(); Combat.shots.clear()
      Teams.assign = mapOf(-1 to 1001, -2 to 1002)
      val m = BotManager { sos }
      val left = if (swap == 0) a else b; val right = if (swap == 0) b else a
      val ba = m.add(left, Vector3(-35f, 0f, 0f) to 90f, BotSkill.entries[1], false)
      val bb = m.add(right, Vector3(35f, 0f, 0f) to 270f, BotSkill.entries[1], false)
      CombatWorld.add(ba); CombatWorld.add(bb)
      ba.protectedFor = 0f; bb.protectedFor = 0f
      var t = 0f
      while (t < 90f && ba.alive && bb.alive) { m.update(1f / 20f); Combat.shots.update(1f / 20f); ba.update(1f / 20f); bb.update(1f / 20f); t += 1f / 20f; if ((t * 20).toInt() % 6 == 0) FakeEcs.forget() }
      played++
      val fa = ba.total / ba.maxTotal; val fb = bb.total / bb.maxTotal
      val winner = when { !ba.alive && bb.alive -> right; !bb.alive && ba.alive -> left; ba.alive && bb.alive && abs(fa - fb) > 0.15f -> if (fa > fb) left else right; else -> -1 }
      games[left]++; games[right]++
      if (winner >= 0 && left != right) wins[winner]++ else if (winner < 0) draws++
      lines += "${BotPresets.get(left).name} vs ${BotPresets.get(right).name}: ${if (winner < 0) "draw" else BotPresets.get(winner).name} (${"%.0f".format(fa * 100)}% / ${"%.0f".format(fb * 100)}% left) t=${"%.0f".format(t)}s"
      m.clear()
      System.gc()
    }
    lines.forEach { println("QA-DUEL $it") }
    for (i in 0 until n) {
      val rate = if (games[i] == 0) 0.0 else wins[i].toDouble() / games[i]
      Qa.metric("balance.winrate.${BotPresets.get(i).name}", rate)
      println("QA-BALANCE ${BotPresets.get(i).name} winrate=${"%.2f".format(rate)} over ${games[i]}")
    }
    Qa.metric("balance.drawShare", draws.toDouble() / played)
    Qa.metric("balance.duels", played.toDouble())
  }

  @Test fun everyWeaponWorks() {
    val sos = mockk<com.meta.spatial.toolkit.SceneObjectSystem>(relaxed = true)
    val weapons = PartCatalog.all.filter { it.category == "weapon" && it.stat("damage") > 0f && !it.isCustom }
    val shoulder = PartCatalog.all.filter { it.category == "shoulder" && it.stat("damage") > 0f && !it.isCustom }
    val back = PartCatalog.all.filter { it.category == "back" && it.stat("damage") > 0f && !it.isCustom }
    Qa.expect("weapons", weapons.size + shoulder.size + back.size)
    val dps = LinkedHashMap<String, Double>()
    val entries = weapons.map { it to Slot.WEAPON_R } + shoulder.map { it to Slot.SHOULDER_R } + back.map { it to Slot.BACK }
    for ((part, slot) in entries) {
      CombatWorld.clear(); Combat.shots.clear()
      var bp = MechBlueprint().with(slot, part.id)
      if (slot == Slot.WEAPON_R && bp.part(Slot.ARM_R) == null) bp = bp.with(Slot.ARM_R, "arm_std")
      val me = MechBody(-50, 1, bp); me.pose = Pose(Vector3(0f, 0f, 0f), Quaternion(0f, 0f, 0f))
      val melee = part.meta.optString("fire") == "melee"
      val dist = if (melee) 4f else if (part.meta.optString("fire") == "mine") 15f else 30f
      val dummy = MechBody(-51, 2, MechBlueprint()); dummy.pose = Pose(Vector3(0f, 0f, dist)); dummy.authoritative = true
      CombatWorld.add(dummy)
      val brain = MechBrain(); brain.body = me; brain.shooter = Shooter(-50, 1)
      brain.restart(bp)
      val asm = MechAssembler { sos }; asm.build(bp, me.pose)
      brain.aimPoint = dummy.aimPoint
      brain.lockTarget = dummy // missiles and rockets need the gaze lock a pilot would have
      val startHp = dummy.total + dummy.shield
      val idx = when (slot) { Slot.WEAPON_R -> 1; Slot.SHOULDER_R -> 3; else -> 4 }
      var t = 0f; var fired = 0
      val charges = part.stat("charge") > 0f
      try {
        while (t < 20f) {
          if (charges) { if ((t % 1.6f) < 1.3f) brain.trigger(idx) } else brain.trigger(idx); brain.update(1f / 30f, asm, me.pose); Combat.shots.update(1f / 30f); dummy.update(1f / 30f)
          t += 1f / 30f; if (!dummy.alive) break
          if ((t * 30).toInt() % 10 == 0) FakeEcs.forget()
        }
        // charge weapons release when the trigger lets go
        brain.update(0.3f, asm, me.pose); Combat.shots.update(0.3f)
      } catch (e: Throwable) { Qa.crash("weapon", "weapon-crash:${part.id}", e) }
      val dealt = startHp - (dummy.total + dummy.shield)
      val rate = dealt / t.toDouble()
      dps[part.id] = rate
      Qa.cover("weapons", part.id)
      println("QA-WEAPON ${part.id} slot=$slot dealt=${"%.0f".format(dealt)} in ${"%.1f".format(t)}s dps=${"%.1f".format(rate)} dummyAlive=${dummy.alive}")
      if (dealt <= 0.5f) Qa.report("weapon", 2, "weapon-no-damage:${part.id}", "${part.id} (${part.name}) dealt no damage to a dummy ${dist.toInt()} m away in 20 s")
      asm.destroy()
    }
    val vals = dps.filterValues { it > 0 }.values.sorted()
    if (vals.isNotEmpty()) {
      val med = vals[vals.size / 2]
      Qa.metric("weapons.dps.median", med); Qa.metric("weapons.dps.max", vals.last()); Qa.metric("weapons.dps.min", vals.first())
      dps.forEach { (id, v) ->
        if (v > 0 && v > med * 6) Qa.report("balance", 2, "weapon-overtuned:$id", "$id deals ${"%.0f".format(v)} dps vs median ${"%.0f".format(med)}")
        if (v > 0 && v < med / 8) Qa.report("balance", 1, "weapon-weak:$id", "$id deals ${"%.1f".format(v)} dps vs median ${"%.0f".format(med)}")
      }
    }
  }
}
