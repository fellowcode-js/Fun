package com.mechbuilder.vr.qa

import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.Mode
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.util.Random

/**
 * The playtester plays every mode on every map in every style, with random mechs, and the world is checked after
 * every step. The matrix is split into shards that each run in their own JVM (the mock layer that stands in for the
 * headset's engine remembers every call, so one JVM cannot hold the whole matrix).
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
abstract class QaPlaythroughBase(private val shard: Int, private val shards: Int = 16) {
  private val ctx get() = ApplicationProvider.getApplicationContext<android.content.Context>()

  @Test fun play() {
    Qa.reset()
    com.mechbuilder.vr.mech.PartCatalog.load(ctx)
    Qa.expect("mode", Mode.entries.size); Qa.expect("map", GameState.MAPS.size); Qa.expect("skill", 3)
    Qa.expect("style", PlayBot.Style.entries.size); Qa.expect("commands", 16)
    val rnd = Random(2024)
    var n = 0
    for (mode in Mode.entries) for (map in GameState.MAPS.map { it.first }) for (style in PlayBot.Style.entries) {
      val idx = n++
      val useBp = rnd.nextFloat() < 0.6f
      val bp = if (useBp) Scenario.randomBlueprint(rnd) else null
      val bots = rnd.nextInt(6); val skill = rnd.nextInt(3)
      if (idx % shards != shard) continue
      val seed = 1000L + idx
      val o = Scenario.play(ctx, seed, mode, map, bots, skill, style, bp, maxSeconds = if (mode == Mode.SURVIVAL) 150f else 75f, fixedDt = if (idx % 3 == 0) 1f / 20f else null)
      println("QA run $seed $mode/$map $style finished=${o.finished} k/d=${o.kills}/${o.deaths} '${o.title}' avgMs=${"%.2f".format(o.stepMsAvg)} maxMs=${"%.0f".format(o.stepMsMax)}")
    }
    Qa.write("qa-playthrough-$shard.json")
  }
}
