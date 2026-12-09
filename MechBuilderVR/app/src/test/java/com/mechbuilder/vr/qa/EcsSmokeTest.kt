package com.mechbuilder.vr.qa

import com.mechbuilder.vr.game.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class EcsSmokeTest {
  @Test fun gameBoots() {
    val h = GameHarness()
    try {
      h.step()
      println("SMOKE stage=${GameState.stage}")
      GameState.send(Command.Solo); h.step()
      println("SMOKE stage=${GameState.stage}")
      GameState.send(Command.StartMatch); h.step()
      println("SMOKE stage=${GameState.stage} bots=${GameState.scores.size}")
      h.run(20f)
      println("SMOKE ran, clock=${GameState.clock} live=${FakeEcs.live}")
    } catch (t: Throwable) { println("SMOKE FAIL $t"); t.printStackTrace(System.out); throw t } finally { h.close() }
  }
}
