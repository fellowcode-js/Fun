package com.mechbuilder.vr.game

import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.combat.BOT_TEAM
import com.mechbuilder.vr.combat.BotPresets
import com.mechbuilder.vr.combat.teamOfPlayer
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.lerpTo
import com.mechbuilder.vr.mech.Ground
import com.mechbuilder.vr.orientFrom
import com.mechbuilder.vr.yawFacing
import com.mechbuilder.vr.mech.MechAssembler
import com.mechbuilder.vr.mech.MechBlueprint
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.SceneObjectSystem
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.sin

/** Poses travel as 9 numbers: position, forward and up. No quaternion internals needed. */
object PoseCodec {
  fun toJson(p: Pose): JSONArray {
    val f = p.q * Vector3.Forward
    val u = p.q * Vector3(0f, 1f, 0f)
    return JSONArray(listOf(p.t.x, p.t.y, p.t.z, f.x, f.y, f.z, u.x, u.y, u.z).map { Math.round(it * 1000f) / 1000.0 })
  }

  fun fromJson(a: JSONArray?): Pose? {
    if (a == null || a.length() < 9) return null
    fun v(i: Int) = a.getDouble(i).toFloat()
    return Pose(Vector3(v(0), v(1), v(2)), orientFrom(Vector3(v(3), v(4), v(5)), Vector3(v(6), v(7), v(8))))
  }
}

/**
 * The other pilots and bots in a match. Each is a mech (parked on its spawn until it starts moving) and, for
 * pilots, an avatar. Every one is also a [CombatWorld] target, so your shots hit them and show effects; only their
 * owner takes the damage.
 */
class RemotePlayers(private val sceneObjects: () -> SceneObjectSystem) {
  private class Remote(val id: Int, val avatar: PilotAvatar?, val mech: MechAssembler, val body: MechBody, val bp: MechBlueprint) {
    var head: Pose? = null
    var left: Pose? = null
    var right: Pose? = null
    var shown: Vector3? = null
    var mechTarget: Pose? = null
    var mechShown: Vector3? = null
    var phase = 0f
    var alive = true
    var spawn: Pose? = null
  }

  private val remotes = HashMap<Int, Remote>()
  private companion object { const val MAX_REMOTES = 24 }

  private fun spawnPose(spawn: SpawnPoint): Pose {
    val rad = Math.toRadians(spawn.headingDeg.toDouble())
    return Pose(spawn.pos, yawFacing(Math.sin(rad).toFloat(), Math.cos(rad).toFloat()))
  }

  fun add(id: Int, bp: MechBlueprint, spawn: SpawnPoint) {
    remove(id)
    if (remotes.size >= MAX_REMOTES) return
    val avatar = PilotAvatar(sceneObjects)
    avatar.setColors(bp.paint)
    val mech = MechAssembler(sceneObjects)
    val pose = spawnPose(spawn)
    mech.build(bp, pose)
    val body = MechBody(id, teamOfPlayer(id), bp).also { it.authoritative = false; it.pose = pose }
    CombatWorld.add(body)
    remotes[id] = Remote(id, avatar, mech, body, bp).also { it.mechTarget = pose; it.spawn = pose }
  }

  /** A bot seen from a client. Bots are simulated on the host only; this is just its picture and its hit boxes. */
  fun addBot(id: Int, preset: Int, pose: Pose) {
    if (id >= 0 || remotes.size >= MAX_REMOTES) return // bots have negative ids; a host cannot make us draw unlimited mechs
    val bp = BotPresets.get(preset).bp
    val mech = MechAssembler(sceneObjects)
    mech.build(bp, pose)
    val body = MechBody(id, com.mechbuilder.vr.combat.teamOfBot(id), bp).also { it.authoritative = false; it.pose = pose }
    CombatWorld.add(body)
    remotes[id] = Remote(id, null, mech, body, bp).also { it.mechTarget = pose; it.spawn = pose }
  }

  fun has(id: Int) = remotes.containsKey(id)

  /** Applies a "pose" message ({"h":[..],"l":[..],"r":[..],"m":[..]}). "m" is the mech, sent once the pilot is driving. */
  fun applyPose(id: Int, j: JSONObject) {
    val r = remotes[id] ?: return
    r.head = PoseCodec.fromJson(j.optJSONArray("h")) ?: r.head
    r.left = PoseCodec.fromJson(j.optJSONArray("l"))
    r.right = PoseCodec.fromJson(j.optJSONArray("r"))
    PoseCodec.fromJson(j.optJSONArray("m"))?.let { r.mechTarget = it }
  }

  /** Applies one bot snapshot from the host. Creates the bot's picture the first time it is seen. */
  fun applyBot(o: JSONObject) {
    val id = o.optInt("i")
    val pose = PoseCodec.fromJson(o.optJSONArray("p")) ?: return
    if (!has(id)) addBot(id, o.optInt("k"), pose)
    val r = remotes[id] ?: return
    r.mechTarget = pose
    val a = o.optInt("a", 1) == 1
    if (a && !r.alive) revive(id) else if (!a && r.alive) kill(id)
  }

  /** Blows a remote mech up and takes it out of the fight until [revive]. */
  fun kill(id: Int) {
    val r = remotes[id] ?: return
    if (!r.alive) return
    r.alive = false
    val c = r.body.zoneCentre(Zone.TORSO)
    Vfx.explosion(c, 3f)
    Sfx.play("mech_death", c, 1f, reach = 160f)
    r.mech.destroy()
    CombatWorld.remove(r.body)
  }

  fun revive(id: Int, at: Pose? = null) {
    val r = remotes[id] ?: return
    if (r.alive) return
    r.alive = true
    val pose = at ?: r.mechTarget ?: r.spawn ?: return
    r.body.reset(r.bp)
    r.body.authoritative = false
    r.mechShown = null
    r.mech.build(r.bp, pose)
    r.body.pose = pose
    CombatWorld.add(r.body)
    Sfx.play("respawn", pose.t, 0.8f, reach = 80f)
  }

  /** Call every frame: eases each avatar and mech toward its latest pose so 15 updates a second look smooth. */
  fun update(dt: Float) {
    for (r in remotes.values) {
      r.head?.let { h ->
        val shown = r.shown?.lerpTo(h.t, 0.35f) ?: h.t
        r.shown = shown
        val ground = Ground.y(shown.x, shown.z)
        r.avatar?.update(Pose(shown, h.q), r.left, r.right, ground)
      }
      val mt = r.mechTarget ?: continue
      if (!r.alive) continue
      val prev = r.mechShown
      val p = prev?.lerpTo(mt.t, (dt * 12f).coerceIn(0.05f, 1f)) ?: mt.t
      r.mechShown = p
      val moved = if (prev != null) p.dist2(prev) else 0f
      val speed = kotlin.math.sqrt(moved) / kotlin.math.max(dt, 1e-3f)
      val moving = speed > 0.6f
      if (moving) {
        val before = r.phase
        r.phase += speed * dt * 0.55f
        if (r.phase.toInt() != before.toInt()) Sfx.play("footstep", p, 0.7f, reach = 70f)
      }
      val bob = if (moving) sin(r.phase * 6.2832f) * 0.05f else 0f
      val shownPose = Pose(Vector3(p.x, p.y + bob, p.z), mt.q)
      r.mech.setPose(shownPose)
      r.body.pose = Pose(p, mt.q)
    }
  }

  private fun Vector3.dist2(o: Vector3): Float { val dx = x - o.x; val dy = y - o.y; val dz = z - o.z; return dx * dx + dy * dy + dz * dz }

  fun remove(id: Int) {
    remotes.remove(id)?.let { it.avatar?.destroy(); it.mech.destroy(); CombatWorld.remove(it.body) }
  }

  fun clear() {
    remotes.values.forEach { it.avatar?.destroy(); it.mech.destroy(); CombatWorld.remove(it.body) }
    remotes.clear()
  }

  val ids get() = remotes.keys.toList()
}
