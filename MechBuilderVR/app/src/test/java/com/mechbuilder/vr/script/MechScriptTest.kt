package com.mechbuilder.vr.script

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Plain JVM tests for the MechScript interpreter. Run with: ./gradlew testDebugUnitTest */
class MechScriptTest {
  private class FakeHost : ScriptHost {
    val fired = ArrayList<Double>()
    val said = ArrayList<String>()
    override val functions = mapOf("fire" to 1..1)
    override fun read(name: String): Any? = when (name) { "hp" -> 80.0; "LEFT" -> 0.0; "RIGHT" -> 1.0; else -> null }
    override fun call(name: String, args: List<Any>): Any? { if (name == "fire") fired += args[0] as Double; return null }
    override fun log(text: String) { said += text }
  }

  private val names = ScriptNames(setOf("btn", "dial"), setOf("hp", "LEFT", "RIGHT"), mapOf("fire" to 1..1))

  private fun run(src: String, host: FakeHost = FakeHost()): Pair<ScriptRuntime, FakeHost> {
    val c = MechScript.compile(src, names)
    assertNull(c.error?.toString(), c.error)
    val rt = ScriptRuntime(c.program!!, host)
    rt.start()
    return rt to host
  }

  @Test fun arithmeticAndPrecedence() {
    val (rt, _) = run("a = 2 + 3 * 4\nb = (2 + 3) * 4\nc = 10 % 4\nd = -a + 1")
    assertEquals(14.0, rt.num("a"), 1e-9)
    assertEquals(20.0, rt.num("b"), 1e-9)
    assertEquals(2.0, rt.num("c"), 1e-9)
    assertEquals(-13.0, rt.num("d"), 1e-9)
  }

  @Test fun pressFiresHandlerOncePerPress() {
    val (rt, host) = run("on press btn { fire(LEFT) }")
    rt.setInput("btn", 1.0); rt.setInput("btn", 1.0); rt.setInput("btn", 0.0); rt.setInput("btn", 1.0)
    assertEquals(listOf(0.0, 0.0), host.fired)
  }

  @Test fun ifElseAndLogic() {
    val (rt, _) = run("let t = 5\nif t > 3 and not (t > 9) { x = 1 } else if t == 5 { x = 2 } else { x = 3 }")
    assertEquals(1.0, rt.num("x"), 1e-9)
  }

  @Test fun everyAndAfterTimers() {
    val (rt, host) = run("every 1 { n += 1 }\non press btn { after 0.5 { fire(RIGHT) } }")
    rt.setInput("btn", 1.0)
    repeat(11) { rt.tick(0.1) }            // t = 1.1
    assertEquals(listOf(1.0), host.fired)   // the delayed shot ran
    assertEquals(1.0, rt.num("n"), 1e-9)    // the 1 second timer ran once
  }

  @Test fun whenFiresOnRisingEdgeOnly() {
    val (rt, host) = run("when dial > 0.5 { fire(LEFT) }")
    rt.setInput("dial", 0.9); rt.tick(0.016); rt.tick(0.016)
    rt.setInput("dial", 0.1); rt.tick(0.016)
    rt.setInput("dial", 0.8); rt.tick(0.016)
    assertEquals(2, host.fired.size)
  }

  @Test fun userFunctionsReturnValues() {
    val (rt, _) = run("def sq(x) { return x * x }\ny = sq(7) + sq(2)")
    assertEquals(53.0, rt.num("y"), 1e-9)
  }

  @Test fun repeatIsBoundedAndWorks() {
    val (rt, _) = run("repeat 4 { total += 2 }")
    assertEquals(8.0, rt.num("total"), 1e-9)
  }

  @Test fun approachMovesTowardsTargetAtASetSpeed() {
    val (rt, _) = run("always { approach(door, 1, 2) }")
    repeat(10) { rt.tick(0.1) } // 1 second at 2 per second would overshoot; it must stop at 1
    assertEquals(1.0, rt.num("door"), 1e-9)
    val (rt2, _) = run("always { approach(door, 1, 0.5) }")
    repeat(10) { rt2.tick(0.1) }
    assertEquals(0.5, rt2.num("door"), 1e-9)
  }

  @Test fun sensorsAreReadableButNotWritable() {
    val (rt, _) = run("x = hp / 2")
    assertEquals(40.0, rt.num("x"), 1e-9)
    val bad = MechScript.compile("hp = 5", names)
    assertNotNull(bad.error)
    assertTrue(bad.error!!.message!!.contains("sensor"))
  }

  @Test fun reportsSyntaxErrorsWithLineNumbers() {
    val c = MechScript.compile("a = 1\nif a > { }\n", names)
    assertNotNull(c.error)
    assertEquals(2, c.error!!.line)
    assertNotNull(MechScript.compile("fire(1, 2)", names).error)   // wrong argument count
    assertNotNull(MechScript.compile("jump()", names).error)       // unknown function
    assertNotNull(MechScript.compile("a = \"open", names).error)   // unterminated text
  }

  @Test fun warnsAboutNamesThatAreNeverSet() {
    val c = MechScript.compile("x = nothing + 1\non press ghost { x = 2 }", names)
    assertNull(c.error)
    assertEquals(2, c.warnings.size)
  }

  @Test fun endlessLoopsAreCutOffNotHung() {
    val (rt, _) = run("always { repeat 1000 { repeat 1000 { z += 1 } } }")
    rt.tick(0.016)
    assertTrue(rt.errors.isNotEmpty())
  }

  @Test fun divisionByZeroIsZeroNotACrash() {
    val (rt, _) = run("a = 5 / 0\nb = 5 % 0")
    assertEquals(0.0, rt.num("a"), 1e-9)
    assertEquals(0.0, rt.num("b"), 1e-9)
  }

  @Test fun textJoinsAndSays() {
    val (_, host) = run("on start { say(\"hp is\", hp) }")
    assertEquals(listOf("hp is 80"), host.said)
  }

  @Test fun everyBuiltInExampleCompiles() {
    for (ex in ScriptExamples.ALL) {
      val c = MechScript.compile(ex.code, names)
      assertNull("${ex.title}: ${c.error}", c.error)
    }
  }

  @Test fun salvoExampleSchedulesDelayedShots() {
    val ex = ScriptExamples.ALL.first { it.title == "Salvo of any size" }
    val host = FakeHost()
    val rt = ScriptRuntime(MechScript.compile(ex.code, names).program!!, host)
    rt.start()
    rt.setInput("fire_r", 1.0)
    repeat(10) { rt.tick(0.1) }
    assertEquals(4, host.fired.size)
  }
}
