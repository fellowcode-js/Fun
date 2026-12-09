package com.mechbuilder.vr.qa

import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.career.Profile
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.mech.BlueprintBundle
import com.mechbuilder.vr.mech.MechAssembler
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.PartCatalog
import com.mechbuilder.vr.mech.Slot
import com.mechbuilder.vr.mech.StatCalc
import com.mechbuilder.vr.script.MechScript
import com.mechbuilder.vr.script.ScriptError
import com.mechbuilder.vr.script.ScriptExamples
import com.mechbuilder.vr.script.ScriptHost
import com.mechbuilder.vr.script.ScriptNames
import com.mechbuilder.vr.script.ScriptRuntime
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import io.mockk.mockk
import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.util.Random
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

/** Fuzzers: scripts, economy, blueprints, network bundles and mech assembly. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class QaFuzzTest {
  private val ctx get() = ApplicationProvider.getApplicationContext<android.content.Context>()
  @Before fun up() { Qa.reset(); PartCatalog.load(ctx); Profile.init(ctx); Profile.resetForTests() }
  @After fun down() { Qa.write("qa-fuzz-${name()}.json") }
  private var current = "x"
  private fun name() = current

  private fun finite(v: Float) = !v.isNaN() && !v.isInfinite()

  // ------------------------------------------------------------------------------------------------ scripts
  private class Host : ScriptHost {
    override val functions = mapOf("fire" to 1..1, "reload" to 1..1, "dash" to 0..0, "flares" to 0..0)
    override fun read(name: String): Any? = when (name) { "hp" -> 80.0; "heat" -> 10.0; "LEFT" -> 0.0; "RIGHT" -> 1.0; "ALL" -> -1.0; else -> null }
    override fun call(name: String, args: List<Any>): Any? = null
    override fun log(text: String) {}
  }

  private fun mutate(src: String, r: Random): String {
    val sb = StringBuilder(src)
    repeat(1 + r.nextInt(6)) {
      if (sb.isEmpty()) return sb.toString()
      val i = r.nextInt(sb.length)
      when (r.nextInt(7)) {
        0 -> sb.deleteCharAt(i)
        1 -> sb.insert(i, "{}()[]+-*/%<>=!,.\"'#\n\t"[r.nextInt(22)])
        2 -> sb.insert(i, listOf("1e308", "0", "-1", "999999999999", "NaN", "every 0 {", "while", "after -1 {", "on press x {", "fire(ALL)", "}", "{")[r.nextInt(12)])
        3 -> { val j = minOf(sb.length, i + r.nextInt(30)); sb.delete(i, j) }
        4 -> sb.append(sb.substring(i, minOf(sb.length, i + r.nextInt(40))))
        5 -> sb.setCharAt(i, (r.nextInt(95) + 32).toChar())
        else -> sb.insert(i, "\n")
      }
    }
    return sb.toString()
  }

  @Test fun scriptFuzz() {
    current = "script"
    val names = ScriptNames(setOf("btn", "dial", "trig_l"), setOf("hp", "heat", "LEFT", "RIGHT", "ALL"), mapOf("fire" to 1..1, "reload" to 1..1, "dash" to 0..0, "flares" to 0..0))
    val seeds = ScriptExamples.ALL.map { it.code } + MechBlueprint().script + listOf(
        "(".repeat(20000), "x = " + "1+".repeat(20000) + "1", "every 0.0001 { fire(ALL) }", "while 1 { }", "a = 1/0\nb = 0/0\nc = a % 0",
        "on press btn { ".repeat(500) + "}".repeat(500), "x = \"" + "z".repeat(100000) + "\"", "let a = 1e308 * 1e308")
    val r = Random(77)
    val pool = Executors.newCachedThreadPool { run -> Thread(null, run, "qa-script", 512L * 1024) .also { it.isDaemon = true } }
    var compiled = 0; var ran = 0
    for (i in 0 until 1500) {
      val src = if (i < seeds.size) seeds[i] else mutate(seeds[r.nextInt(seeds.size)], r)
      val fut = pool.submit {
        val c = MechScript.compile(src, names)
        if (c.program != null) {
          compiled++
          val rt = ScriptRuntime(c.program!!, Host())
          rt.start()
          rt.setInput("btn", 1.0); rt.setInput("dial", 0.7)
          repeat(120) { rt.tick(1.0 / 30.0) }
          rt.setInput("btn", 0.0)
          repeat(30) { rt.tick(0.1) }
          ran++
        }
      }
      try { fut.get(4, TimeUnit.SECONDS) }
      catch (e: TimeoutException) { fut.cancel(true); Qa.report("script", 3, "script-hang", "script ran longer than 4 s: ${src.take(70).replace('\n', ' ')}") }
      catch (e: java.util.concurrent.ExecutionException) {
        val c = e.cause ?: e
        if (c is ScriptError) continue
        Qa.crash("script", "script-escape", c, src.take(60).replace('\n', ' '))
      }
    }
    Qa.metric("script.compiled", compiled.toDouble()); Qa.metric("script.ran", ran.toDouble())
    pool.shutdownNow()
  }

  // ------------------------------------------------------------------------------------------------ economy
  @Test fun economyFuzz() {
    current = "economy"
    val r = Random(5)
    var lastXp = 0; var lastRank = 0; var lastMedals = 0
    val modes = listOf("DEATHMATCH", "TEAM", "KOTH", "SURVIVAL", "", "weird")
    val maps = listOf("desert", "frost", "", "x")
    var day = Profile.today()
    var spent = 0
    for (i in 0 until 4000) {
      when (r.nextInt(10)) {
        0 -> day += r.nextInt(3)
        1, 2 -> { // try to buy something
          val id = PartCatalog.all.elementAt(r.nextInt(PartCatalog.all.size)).id
          val before = Profile.credits; val ownedBefore = Profile.isOwned(id); val canBuy = Profile.canBuy(id)
          Profile.buy(id)
          if (!canBuy && Profile.credits != before) Qa.report("economy", 3, "bought-without-checks", "buy($id) changed credits though canBuy was false")
          if (ownedBefore && Profile.credits != before) Qa.report("economy", 3, "double-charge", "owned part $id charged again")
          if (canBuy) spent += before - Profile.credits
        }
        else -> {
          val kills = r.nextInt(25) - (if (r.nextInt(20) == 0) 5 else 0); val deaths = r.nextInt(12); val waves = r.nextInt(14)
          val p = Profile.award(kills.coerceAtLeast(0), deaths, r.nextBoolean(), waves, modes[r.nextInt(modes.size)], maps[r.nextInt(maps.size)], day)
          if (p.credits < 0 || p.xp < 0) Qa.report("economy", 2, "negative-payout", "payout ${p.credits}/${p.xp}")
          p.lines()
        }
      }
      if (Profile.credits < 0) Qa.report("economy", 3, "negative-credits", "credits ${Profile.credits}")
      if (Profile.xp < lastXp) Qa.report("economy", 3, "xp-went-down", "xp ${Profile.xp} < $lastXp")
      if (Profile.rankIndex < lastRank) Qa.report("economy", 3, "rank-went-down", "rank ${Profile.rankIndex} < $lastRank")
      lastXp = Profile.xp; lastRank = Profile.rankIndex
      for (c in com.mechbuilder.vr.career.Contracts.contracts) if (com.mechbuilder.vr.career.Contracts.progress.getOrElse(com.mechbuilder.vr.career.Contracts.contracts.indexOf(c)) { 0 } < 0) Qa.report("economy", 2, "negative-progress", "contract progress below 0")
    }
    Qa.metric("economy.spent", spent.toDouble())

    // pacing: a typical pilot (2 kills, 2 deaths, wins a third) buys the best part as soon as they can
    Profile.resetForTests(); Profile.init(ctx)
    var matches = 0; val reach = IntArray(Profile.RANKS.size) { -1 }
    val rr = Random(9)
    while (matches < 3000 && Profile.rankIndex < Profile.RANKS.size - 1) {
      matches++
      Profile.award(rr.nextInt(4), rr.nextInt(4), rr.nextInt(3) == 0, 0, "DEATHMATCH", "desert", Profile.today() + matches / 4)
      if (reach[Profile.rankIndex] < 0) reach[Profile.rankIndex] = matches
    }
    for (i in reach.indices) Qa.metric("pacing.matchesToRank$i", reach[i].toDouble())
    Qa.metric("pacing.matchesToLegend", if (Profile.rankIndex == Profile.RANKS.size - 1) matches.toDouble() else 9999.0)
  }

  // ------------------------------------------------------------------------------------------------ blueprints
  @Test fun blueprintFuzz() {
    current = "blueprint"
    val r = Random(11)
    FakeEcs.install()
    val sos = mockk<com.meta.spatial.toolkit.SceneObjectSystem>(relaxed = true)
    try {
      Qa.expect("parts", PartCatalog.all.count { !it.isCustom })
      var deployable = 0; var total = 0
      repeat(400) { i ->
        var bp = MechBlueprint(name = "f$i")
        for (slot in Slot.entries) {
          val o = PartCatalog.forSlot(slot)
          if (o.isNotEmpty() && r.nextFloat() < 0.8f) { val p = o[r.nextInt(o.size)]; bp = bp.with(slot, p.id); Qa.cover("parts", p.id) }
          if (r.nextFloat() < 0.5f) bp = bp.withScale(slot, com.mechbuilder.vr.mech.PartScale(0.6f + r.nextFloat(), 0.6f + r.nextFloat(), 0.6f + r.nextFloat()))
        }
        total++
        val st = StatCalc.compute(bp)
        if (st.deployable) deployable++
        listOf(st.mass, st.armor, st.powerBalance, st.height, st.heatCapacity, st.shield, st.topSpeed, st.damagePerSecond, st.heatPerSecond, st.capacity, st.load, st.sensorRange).forEach { if (!finite(it)) Qa.report("stats", 3, "nan-stat", "non-finite stat for ${bp.parts}") }
        // json round trip
        val back = MechBlueprint.fromJson(bp.toJson())
        if (back.parts != bp.parts || back.name != bp.name || back.paint != bp.paint) Qa.report("blueprint", 2, "roundtrip-mismatch", "blueprint json round trip differs (${bp.name})")
        for (slot in Slot.entries) { val a = bp.scale(slot); val b = back.scale(slot); if (kotlin.math.abs(a.x - b.x) > 0.011f || kotlin.math.abs(a.y - b.y) > 0.011f || kotlin.math.abs(a.z - b.z) > 0.011f) Qa.report("blueprint", 2, "scale-roundtrip", "scale of $slot differs after save/load") }
        // body + assembly
        try {
          val body = MechBody(-1, 7, bp)
          body.pose = Pose(Vector3(10f, 0f, 5f))
          for (s in body.spheres()) if (!finite(s.c.x) || !finite(s.c.y) || !finite(s.c.z)) Qa.report("combat", 3, "nan-sphere", "hit sphere non-finite for ${bp.parts}")
          if (st.deployable) {
            val asm = MechAssembler { sos }
            val before = FakeEcs.live
            asm.build(bp, Pose(Vector3(0f, 0f, 0f)))
            for (slot in listOf(Slot.WEAPON_L, Slot.WEAPON_R, Slot.SHOULDER_L, Slot.SHOULDER_R, Slot.BACK)) {
              val part = bp.part(slot)
              val hasArm = when (slot) { Slot.WEAPON_L -> bp.part(Slot.ARM_L) != null; Slot.WEAPON_R -> bp.part(Slot.ARM_R) != null; else -> true }
              if (part != null && hasArm && part.stat("damage") > 0f && asm.muzzles[slot].isNullOrEmpty()) Qa.report("assembly", 2, "weapon-without-muzzle:${part.id}", "${part.id} in $slot has no muzzle: it would not shoot")
            }
            asm.destroy()
            if (FakeEcs.live > before + 5) Qa.report("lifetime", 2, "assembler-leak", "assembler left ${FakeEcs.live - before} entities behind after destroy")
          }
        } catch (e: Throwable) { Qa.crash("assembly", "assemble-crash", e, bp.parts.toString().take(80)) }
        FakeEcs.forget()
      }
      Qa.metric("blueprint.deployableShare", deployable.toDouble() / total)
    } finally { FakeEcs.uninstall(); io.mockk.unmockkAll() }
  }

  // ------------------------------------------------------------------------------------------------ network bundles
  private fun junk(r: Random, depth: Int = 0): Any? = when (r.nextInt(if (depth > 3) 6 else 9)) {
    0 -> null; 1 -> r.nextInt(); 2 -> r.nextDouble() * 1e12; 3 -> "x".repeat(r.nextInt(500)); 4 -> r.nextBoolean(); 5 -> -1
    6 -> JSONArray().also { a -> repeat(r.nextInt(6)) { a.put(junk(r, depth + 1)) } }
    7 -> JSONObject().also { o -> repeat(r.nextInt(6)) { o.put(listOf("bp", "name", "parts", "customs", "forges", "shapes", "script", "controls", "p", "s", "a", "scales", "paint")[r.nextInt(13)], junk(r, depth + 1)) } }
    else -> Double.MAX_VALUE
  }

  @Test fun bundleFuzz() {
    current = "bundle"
    val r = Random(3)
    val good = BlueprintBundle.toJson(MechBlueprint())
    repeat(1500) { i ->
      val j = if (i % 2 == 0) JSONObject(good.toString()).also { o -> o.put(listOf("bp", "customs", "forges")[r.nextInt(3)], junk(r)) } else (junk(r) as? JSONObject ?: JSONObject())
      try { BlueprintBundle.fromJson(j) } catch (e: Throwable) { Qa.crash("net", "bundle-escape", e, j.toString().take(80)) }
    }
  }
}
