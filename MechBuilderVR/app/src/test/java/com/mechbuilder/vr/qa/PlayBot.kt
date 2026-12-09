package com.mechbuilder.vr.qa

import com.mechbuilder.vr.combat.Arena
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Obstacles
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.combat.feet
import com.mechbuilder.vr.game.Command
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.Mode
import com.mechbuilder.vr.game.Stage
import com.mechbuilder.vr.mech.Combat
import com.mechbuilder.vr.mech.Ground
import com.meta.spatial.core.Vector3
import java.util.Random
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.sin

/**
 * The playtester. It sits in the player's mech and plays the way different kinds of people do: the hunter who fights,
 * the coward who runs, the AFK player, the button masher, the griefer who blows themselves up, the one whose
 * head tracking glitches, and the menu tapper who hammers every button at the worst moment.
 */
class PlayBot(private val h: GameHarness, private val rnd: Random, val style: Style) {
  enum class Style { HUNTER, COWARD, AFK, MASHER, GRIEFER, GLITCHER, MENU_TAPPER, CAPTURER }

  var shotsFired = 0
  var distance = 0f
  private var t = 0f
  private var wander = 0f
  private var wanderDir = 0f
  private var cmdTimer = 0f

  private fun enemies(): List<com.mechbuilder.vr.combat.Target> {
    val me = h.playerBody ?: return emptyList()
    return CombatWorld.all().filter { it.alive && it.id != me.id && it.team != me.team }
  }

  fun act(dt: Float) {
    t += dt
    if (style == Style.MENU_TAPPER) tapMenus(dt)
    if (GameState.stage != Stage.MATCH) return
    val body = h.playerBody ?: return
    val pose = h.mechPose ?: return
    if (!body.alive || h.wrecked) return
    val foes = enemies()
    val me = pose.t
    val target = foes.minByOrNull { hypot(it.feet().x - me.x, it.feet().z - me.z) }
    var dx = 0f; var dz = 0f; var speed = 0f
    when (style) {
      Style.HUNTER, Style.MENU_TAPPER, Style.MASHER -> if (target != null) {
        val f = target.feet(); dx = f.x - me.x; dz = f.z - me.z
        val d = hypot(dx, dz)
        // close to ~22 m, then circle-strafe (a real pilot never stands still against a gatling)
        val fwd = if (d > 26f) 1f else if (d < 16f) -0.8f else 0f
        val side = if (sin(t * 0.5f) > 0f) 0.8f else -0.8f
        val ux = dx / max(d, 1e-3f); val uz = dz / max(d, 1e-3f)
        val mx = ux * fwd - uz * side; val mz = uz * fwd + ux * side
        dx = mx; dz = mz; speed = 16f
      }
      Style.COWARD -> if (target != null) { val f = target.feet(); dx = me.x - f.x; dz = me.z - f.z; speed = 9f }
      Style.AFK -> {}
      Style.GRIEFER -> { wander -= dt; if (wander <= 0f) { wander = 2f; wanderDir = rnd.nextFloat() * 6.28f }; dx = cos(wanderDir); dz = sin(wanderDir); speed = 5f }
      Style.GLITCHER -> { dx = rnd.nextFloat() - 0.5f; dz = rnd.nextFloat() - 0.5f; speed = 12f }
      Style.CAPTURER -> { dx = -me.x; dz = -me.z; speed = if (hypot(me.x, me.z) > 8f) 9f else 0f } // the hill is near the middle
    }
    val len = hypot(dx, dz)
    var nx = me.x; var nz = me.z
    if (len > 1e-3f && speed != 0f) {
      val k = speed * body.speedFactor * dt / len
      nx += dx * k; nz += dz * k
    }
    if (style == Style.GLITCHER && rnd.nextFloat() < 0.01f) { // tracking loss: the pose jumps a long way
      val far = floatArrayOf(0f, 1e3f, -1e3f, 1e5f, -3e4f)
      nx = far[rnd.nextInt(far.size)]; nz = far[rnd.nextInt(far.size)]
    }
    val r = hypot(nx, nz)
    val lim = Arena.radius - 2f
    if (r > lim) { nx *= lim / r; nz *= lim / r }
    val (px, pz) = Obstacles.push(nx, nz, 2.2f)
    distance += hypot(px - me.x, pz - me.z)
    val gy = Ground.y(px, pz)
    val yaw = if (target != null) Math.toDegrees(kotlin.math.atan2((target.feet().x - px).toDouble(), (target.feet().z - pz).toDouble())).toFloat() else (t * 20f)
    val np = h.poseAt(Vector3(px, gy, pz), yaw)
    h.mechPose = np
    body.pose = np

    val br = h.brain
    br.aimPoint = when {
      style == Style.GRIEFER -> Vector3(px, gy, pz).add(Vector3(0f, 0f, 2f)) // shoot the ground at your own feet
      target != null -> (target as? MechBody)?.aimPoint ?: target.feet().add(Vector3(0f, 2f, 0f))
      else -> null
    }
    fun pull(slot: Int) { br.trigger(slot); shotsFired++ }
    when (style) {
      Style.AFK -> {}
      Style.MASHER -> { for (s in 0..4) pull(s); if (rnd.nextFloat() < 0.2f) br.reloadAll(); if (rnd.nextFloat() < 0.1f) br.onDash?.invoke(); if (rnd.nextFloat() < 0.1f) br.onFlares?.invoke() }
      Style.COWARD -> if (target != null && rnd.nextFloat() < 0.3f) pull(rnd.nextInt(5))
      else -> if (target != null || style == Style.GRIEFER) {
        val d = target?.let { hypot(it.feet().x - px, it.feet().z - pz) } ?: 0f
        if (style == Style.GRIEFER || d < 140f) { pull(0); pull(1); if (rnd.nextFloat() < 0.6f) pull(2 + rnd.nextInt(3)) }
      }
    }
    if (rnd.nextFloat() < 0.01f) br.onFlares?.invoke()
    if (rnd.nextFloat() < 0.01f) br.onDash?.invoke()
    if (rnd.nextFloat() < 0.004f) br.reloadAll()
  }

  /** Hammers menu commands at random, in any stage. */
  private fun tapMenus(dt: Float) {
    cmdTimer -= dt
    if (cmdTimer > 0f) return
    cmdTimer = 0.2f + rnd.nextFloat() * 2f
    val maps = listOf("desert", "frost", "", "nonsense", "../etc", "x".repeat(300))
    val pick = rnd.nextInt(18)
    val c: Command = when (pick) {
      0 -> Command.Solo; 1 -> Command.Leave; 2 -> Command.EndMatch; 3 -> Command.StartMatch; 4 -> Command.StartMatch
      5 -> Command.OpenMenu; 6 -> Command.CloseMenu; 7 -> Command.OpenBay
      8 -> Command.SetBots(rnd.nextInt(30) - 10); 9 -> Command.SetMode(Mode.entries[rnd.nextInt(Mode.entries.size)])
      10 -> Command.SetSkill(rnd.nextInt(9) - 3); 11 -> Command.PickMap(maps[rnd.nextInt(maps.size)])
      12 -> Command.ToggleReady; 13 -> Command.Browse; 14 -> Command.StopBrowse
      15 -> Command.Join("", 0); 16 -> Command.Join("999.999.1.1", -5); else -> Command.Host
    }
    com.mechbuilder.vr.qa.Qa.cover("commands", c::class.java.simpleName)
    GameState.send(c)
  }

  fun describe() = "style=$style t=${"%.0f".format(t)}s shots=$shotsFired dist=${"%.0f".format(distance)}m"
}
