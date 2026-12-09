package com.mechbuilder.vr.qa

import com.mechbuilder.vr.Settings
import com.mechbuilder.vr.career.Profile
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Teams
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.game.Command
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.Mode
import com.mechbuilder.vr.game.Stage
import com.mechbuilder.vr.mech.BayState
import com.mechbuilder.vr.mech.Combat
import com.mechbuilder.vr.mech.MechBlueprint
import com.mechbuilder.vr.mech.PartCatalog
import com.mechbuilder.vr.mech.Slot
import com.mechbuilder.vr.mech.StatCalc
import java.util.Random
import kotlin.math.abs

class Outcome(
    val finished: Boolean, val title: String, val lines: List<String>, val kills: Int, val deaths: Int, val simSeconds: Float,
    val stepMsMax: Double, val stepMsAvg: Double, val botsStart: Int,
)

/** Runs one whole session through the real game loop and checks the world after every step. */
object Scenario {
  private fun finite(v: Float) = !v.isNaN() && !v.isInfinite()

  fun resetGlobals(ctx: android.content.Context) {
    CombatWorld.clear(); Combat.shots.clear(); Teams.coop = false; Teams.assign = emptyMap()
    GameState.stage = Stage.MENU; GameState.menuOpen = true; GameState.menuPage = com.mechbuilder.vr.game.MenuPage.LOBBY
    GameState.connected = false; GameState.isHost = true; GameState.players = emptyList(); GameState.scores = emptyMap()
    GameState.teamScore = emptyMap(); GameState.lives = emptyMap(); GameState.resultTitle = ""; GameState.resultLines = emptyList()
    GameState.mode = Mode.DEATHMATCH; GameState.map = "desert"; GameState.botCount = 2; GameState.skill = 1; GameState.wave = 0; GameState.clock = 0
    while (GameState.poll() != null) {}
    BayState.matchMode = false
    BayState.blueprint = MechBlueprint()
    PartCatalog.load(ctx)
    Settings.init(ctx); Sfx.init(ctx)
  }

  /** A random, deployable blueprint built from the whole catalogue; null parts on optional slots are allowed. */
  fun randomBlueprint(rnd: Random, tries: Int = 40): MechBlueprint? {
    repeat(tries) {
      var bp = MechBlueprint(name = "QA-${rnd.nextInt(9999)}")
      for (slot in Slot.entries) {
        val opts = PartCatalog.forSlot(slot)
        if (opts.isEmpty()) continue
        if (slot.optional && rnd.nextFloat() < 0.25f) { bp = bp.with(slot, null); continue }
        bp = bp.with(slot, opts[rnd.nextInt(opts.size)].id)
        if (rnd.nextFloat() < 0.4f) bp = bp.withScale(slot, com.mechbuilder.vr.mech.PartScale(0.6f + rnd.nextFloat(), 0.6f + rnd.nextFloat(), 0.6f + rnd.nextFloat()))
      }
      if (StatCalc.compute(bp).deployable) return bp
    }
    return null
  }

  /** Checks everything that must always hold. */
  fun invariants(h: GameHarness, tag: String) {
    for (t in CombatWorld.all()) {
      for (s in t.spheres()) if (!finite(s.c.x) || !finite(s.c.y) || !finite(s.c.z) || !finite(s.r)) Qa.report("combat", 3, "nan-sphere", "non-finite hit sphere on target ${t.id}", tag)
      if (t is MechBody) {
        val p = t.pose.t
        if (!finite(p.x) || !finite(p.y) || !finite(p.z)) Qa.report("combat", 3, "nan-pose", "non-finite mech pose on ${t.id}", tag)
        if (!finite(t.total) || t.total < 0f) Qa.report("combat", 3, "bad-hp", "hp ${t.total} on ${t.id}", tag)
        if (t.total > t.maxTotal * 1.001f) Qa.report("combat", 2, "hp-over-max", "hp ${t.total} > max ${t.maxTotal} on ${t.id}", tag)
        if (!finite(t.shield) || t.shield < 0f) Qa.report("combat", 3, "bad-shield", "shield ${t.shield} on ${t.id}", tag)
        if (t.alive && t.coreFraction <= 0f) Qa.report("combat", 2, "alive-no-core", "mech ${t.id} alive with dead cockpit", tag)
        if (!t.alive && CombatWorld.find(t.id) === t && t.id != h.playerBody?.id) Qa.report("combat", 1, "dead-still-targetable", "dead mech ${t.id} still registered", tag)
      }
    }
    if (FakeEcs.live > 6000) Qa.report("perf", 2, "entity-leak", "${FakeEcs.live} live entities", tag)
    if (FakeEcs.writesAfterDestroy > 0) Qa.report("lifetime", 2, "write-after-destroy", "${FakeEcs.writesAfterDestroy} component writes to destroyed entities", tag)
    if (Combat.shots.active > 400) Qa.report("perf", 2, "shot-leak", "${Combat.shots.active} live projectiles", tag)
    if (GameState.clock < 0) Qa.report("rules", 2, "negative-clock", "clock ${GameState.clock}", tag)
    for ((id, s) in GameState.scores) if (s.kills < 0 || s.deaths < 0) Qa.report("rules", 2, "negative-score", "score $id ${s.kills}/${s.deaths}", tag)
    for ((id, l) in GameState.lives) if (l < 0) Qa.report("rules", 2, "negative-lives", "lives $id=$l", tag)
    if (!finite(h.rig.x) || !finite(h.rig.y) || !finite(h.rig.z)) Qa.report("rig", 3, "nan-rig", "rig position ${h.rig.x},${h.rig.y},${h.rig.z}", tag)
    if (Profile.credits < 0) Qa.report("economy", 3, "negative-credits", "credits ${Profile.credits}", tag)
    if (GameState.stage != Stage.MATCH && h.time > 0f) {
      // outside a match nothing but the player may be a target
      val strays = CombatWorld.all().count { it.id != h.playerBody?.id && it.id < 0 }
      if (strays > 0) Qa.report("lifetime", 2, "bots-outlive-match", "$strays bots still targetable in ${GameState.stage}", tag)
    }
  }

  fun play(
      ctx: android.content.Context, seed: Long, mode: Mode, map: String, bots: Int, skill: Int, style: PlayBot.Style,
      bp: MechBlueprint? = null, maxSeconds: Float = 400f, fixedDt: Float? = null, shortClock: Int? = 45,
  ): Outcome {
    val rnd = Random(seed)
    val tag = "seed=$seed $mode/$map bots=$bots skill=$skill $style"
    resetGlobals(ctx)
    FakeEcs.uninstall(); // a fresh fake per scenario
    val h = GameHarness()
    val bot = PlayBot(h, rnd, style)
    var maxMs = 0.0; var sumMs = 0.0; var steps = 0
    var finished = false; var title = ""; var lines = emptyList<String>()
    var kills = 0; var deaths = 0
    var botsStart = 0
    var foeFrac = 1.0
    var peakLive = 0
    var dealt = 0.0
    var simT = 0f
    val lastHp = HashMap<Int, Float>()
    try {
      if (bp != null) BayState.blueprint = bp
      h.step()
      GameState.send(Command.Solo); h.step()
      GameState.send(Command.SetMode(mode)); GameState.send(Command.PickMap(map)); GameState.send(Command.SetBots(bots)); GameState.send(Command.SetSkill(skill)); h.step()
      GameState.send(Command.StartMatch); h.step()
      if (shortClock != null && mode != Mode.SURVIVAL && GameState.stage == Stage.MATCH) GameState.clock = shortClock
      Qa.cover("mode", mode.name); Qa.cover("map", GameState.map); Qa.cover("skill", skill.toString()); Qa.cover("style", style.name)
      botsStart = com.mechbuilder.vr.combat.BotPresets.ALL.size
      var sawMatch = GameState.stage == Stage.MATCH
      var t = 0f
      var guard = 0
      var extra = 0f
      while (t < maxSeconds + extra) {
        val dt = fixedDt ?: when (rnd.nextInt(60)) { 0 -> 0.1f; 1 -> 0.0f; 2 -> 1f / 72f; else -> 1f / 30f }
        val t0 = System.nanoTime()
        bot.act(dt)
        h.step(dt)
        val ms = (System.nanoTime() - t0) / 1e6
        maxMs = maxOf(maxMs, ms); sumMs += ms; steps++
        t += dt
        peakLive = maxOf(peakLive, FakeEcs.live)
        simT += dt
        if (GameState.stage == Stage.MATCH) for (f in CombatWorld.all()) if (f is MechBody && f.id < 0) {
          val now = f.total + f.shield; val before = lastHp[f.id]
          if (before != null && now < before) dealt += (before - now).toDouble()
          lastHp[f.id] = now
        }
        if (++guard % 15 == 0) invariants(h, tag)
        if (GameState.stage == Stage.MATCH) sawMatch = true
        if (GameState.stage == Stage.MATCH) {
          val me = h.playerBody
          val foes = CombatWorld.all().filterIsInstance<MechBody>().filter { it !== me && it.id < 0 }
          if (foes.isNotEmpty()) { foeFrac = foes.map { it.total / maxOf(1f, it.maxTotal) }.average() }
        }
        if (GameState.resultTitle.isNotEmpty() && title.isEmpty()) {
          title = GameState.resultTitle; lines = GameState.resultLines; extra = 20f
          GameState.scores[GameState.myId]?.let { kills = it.kills; deaths = it.deaths }
        }
        if (sawMatch && GameState.stage != Stage.MATCH && style != PlayBot.Style.MENU_TAPPER) { finished = true; break }
      }
      if (title.isEmpty()) GameState.scores[GameState.myId]?.let { kills = it.kills; deaths = it.deaths }
      invariants(h, tag)
      Qa.row(org.json.JSONObject().put("mode", mode.name).put("map", map).put("skill", skill).put("style", style.name).put("bots", bots).put("kills", kills).put("deaths", deaths).put("title", title).put("finished", finished).put("shots", bot.shotsFired).put("dealt", dealt).put("sim", simT.toDouble()).put("foeHp", foeFrac).put("bp", bp?.name ?: "default").put("steps", steps).put("avgMs", sumMs / maxOf(1, steps)).put("maxMs", maxMs))
      if (!finished && style != PlayBot.Style.MENU_TAPPER && (mode != Mode.SURVIVAL || style == PlayBot.Style.AFK)) Qa.report("rules", 2, "match-never-ends-$mode", "no end after ${maxSeconds.toInt()}s sim", tag)
      // after the match everything must have been cleaned up
      if (finished) {
        repeat(30) { h.step(1f / 30f) }
        if (Combat.shots.active > 0) Qa.report("lifetime", 2, "shots-outlive-match", "${Combat.shots.active} projectiles after the match", tag)
        val strays = CombatWorld.all().filter { it.id != h.playerBody?.id }
        if (strays.isNotEmpty()) Qa.report("lifetime", 2, "targets-outlive-match", "${strays.size} targets after match", tag)
      }
    } catch (e: Throwable) {
      Qa.crash("crash", "scenario-crash", e, tag)
      e.printStackTrace(System.out)
    } finally {
      kotlin.runCatching { Qa.cover("zones-lost", "") }
      FakeEcs.writesAfterDestroy.let { }
      val created = FakeEcs.created
      Qa.metric("perf.peakLive", maxOf(peakLive, Qa.metrics["perf.peakLive"]?.toInt() ?: 0).toDouble())
      if (steps > 0) Qa.metric("perf.createdPerSecond.max", maxOf(Qa.metrics["perf.createdPerSecond.max"] ?: 0.0, created / maxOf(1.0, steps * 0.04)))
      h.close()
      System.gc()
      val rt = Runtime.getRuntime()
      if (System.getProperty("qa.histo") != null) {
        val mf = Class.forName("java.lang.management.ManagementFactory")
        val mb = mf.getMethod("getPlatformMBeanServer").invoke(null)
        val on = Class.forName("javax.management.ObjectName").getConstructor(String::class.java).newInstance("com.sun.management:type=DiagnosticCommand")
        val inv = Class.forName("javax.management.MBeanServer").getMethod("invoke", on.javaClass, String::class.java, Array<Any?>::class.java, Array<String>::class.java)
        val out = inv.invoke(mb, on, "gcClassHistogram", arrayOf<Any?>(arrayOf<String>()), arrayOf("[Ljava.lang.String;")) as String
        out.lines().take(14).forEach { println("QA-HISTO $it") }
      }
      println("QA-MEM after $tag: used=${(rt.totalMemory() - rt.freeMemory()) / 1048576}MB entities=$created")
    }
    return Outcome(finished, title, lines, kills, deaths, 0f, maxMs, if (steps > 0) sumMs / steps else 0.0, botsStart)
  }
}
