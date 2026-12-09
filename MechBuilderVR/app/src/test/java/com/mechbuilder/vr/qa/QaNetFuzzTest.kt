package com.mechbuilder.vr.qa

import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.game.Command
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.Mode
import com.mechbuilder.vr.game.NetMessage
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.util.Random

/** Hostile or buggy network messages thrown at the real host and client handlers, in the lobby and in a match. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class QaNetFuzzTest {
  private val ctx get() = ApplicationProvider.getApplicationContext<android.content.Context>()
  private val types = listOf("hello", "ready", "pose", "shot", "fl", "dead", "respawn", "_closed", "welcome", "busy", "lobby", "start", "end", "bots", "clock", "callout", "over", "pk", "scores", "nonsense", "")

  private fun junk(r: Random, depth: Int = 0): Any? = when (r.nextInt(if (depth > 2) 7 else 10)) {
    0 -> null; 1 -> r.nextInt(2000) - 1000; 2 -> r.nextDouble() * 1e9 - 5e8; 3 -> "k${r.nextInt(40)}"; 4 -> r.nextBoolean(); 5 -> Double.NaN.toString(); 6 -> 2147483647
    7 -> JSONArray().also { a -> repeat(r.nextInt(12)) { a.put(junk(r, depth + 1)) } }
    8 -> JSONObject().also { o -> repeat(r.nextInt(6)) { o.put(listOf("id", "i", "v", "by", "p", "f", "m", "h", "l", "r", "b", "t", "s", "k", "d", "n", "a", "x", "c", "w", "wa", "ts", "ho", "spawns", "bundles", "teams", "players", "map", "mode", "skill", "bots", "kl", "title", "lines")[r.nextInt(34)], junk(r, depth + 1)) } }
    else -> "-" + r.nextInt(99)
  }

  private fun message(r: Random): NetMessage {
    val o = JSONObject().put("t", types[r.nextInt(types.size)])
    repeat(r.nextInt(8)) {
      o.put(listOf("id", "i", "v", "by", "p", "f", "m", "h", "l", "r", "b", "s", "n", "a", "c", "w", "wa", "ts", "ho", "spawns", "bundles", "teams", "players", "map", "mode", "skill", "bots", "kl", "title", "lines", "x", "bundle", "name")[r.nextInt(33)], junk(r))
    }
    if (r.nextInt(3) == 0) o.put("map", listOf("../../etc/passwd", "", "frost", "desert", "x".repeat(50))[r.nextInt(5)])
    if (r.nextInt(3) == 0) o.put("mode", listOf("DEATHMATCH", "TEAM", "KOTH", "SURVIVAL", "ROYALE", "")[r.nextInt(6)])
    return NetMessage(r.nextInt(8) - 2, o)
  }

  @Test fun hostileMessages() {
    Qa.reset()
    val r = Random(31)
    Scenario.resetGlobals(ctx)
    val h = GameHarness()
    val hostM = com.mechbuilder.vr.game.GameSystem::class.java.getDeclaredMethod("hostMessage", NetMessage::class.java).also { it.isAccessible = true }
    val clientM = com.mechbuilder.vr.game.GameSystem::class.java.getDeclaredMethod("clientMessage", NetMessage::class.java).also { it.isAccessible = true }
    var sent = 0
    try {
      h.step(); GameState.send(Command.Solo); h.step()
      for (round in 0 until 6) {
        if (round % 2 == 1) { GameState.send(Command.SetMode(Mode.entries[r.nextInt(4)])); GameState.send(Command.StartMatch); h.step(); h.run(2f) }
        repeat(600) {
          val m = message(r)
          try {
            (if (r.nextBoolean()) hostM else clientM).invoke(h.game, m)
            sent++
          } catch (e: java.lang.reflect.InvocationTargetException) {
            Qa.crash("net", "message-crash:${m.type}", e.targetException, m.json.toString().take(100))
          }
          if (it % 40 == 0) { try { h.step() } catch (e: Throwable) { Qa.crash("net", "frame-after-message", e, m.type) } }
        }
        Scenario.invariants(h, "net round $round")
      }
    } catch (e: Throwable) { Qa.crash("net", "net-fuzz-harness", e) }
    finally { h.close() }
    Qa.metric("net.messages", sent.toDouble())
    Qa.write("qa-net.json")
  }
}
