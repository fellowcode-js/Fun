package com.mechbuilder.vr.game

import android.content.Context
import androidx.core.net.toUri
import com.mechbuilder.vr.Body
import com.mechbuilder.vr.PlayerRig
import com.mechbuilder.vr.Pointer
import com.mechbuilder.vr.R
import com.mechbuilder.vr.VrConfig
import com.mechbuilder.vr.combat.BOT_TEAM
import com.mechbuilder.vr.combat.AmmoType
import com.mechbuilder.vr.combat.ShotSpec
import com.mechbuilder.vr.combat.BotManager
import com.mechbuilder.vr.combat.BotPresets
import com.mechbuilder.vr.combat.BotSkill
import com.mechbuilder.vr.combat.Bot
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Obstacles
import com.mechbuilder.vr.combat.Teams
import com.mechbuilder.vr.combat.Arena
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.combat.feet
import com.mechbuilder.vr.combat.teamOfPlayer
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.mech.Combat
import com.mechbuilder.vr.mech.Shooter
import com.mechbuilder.vr.mech.BayState
import com.mechbuilder.vr.mech.BlueprintBundle
import com.mechbuilder.vr.mech.MechBaySystem
import com.mechbuilder.vr.mech.MechBlueprint
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.AvatarSystem
import com.meta.spatial.toolkit.Grabbable
import com.meta.spatial.toolkit.GrabbableType
import com.meta.spatial.toolkit.SceneObjectSystem
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.createPanelEntity
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.ConcurrentLinkedQueue
import kotlin.math.abs

/** Direction toward the desert sun in Spatial SDK space. Keep in step with SUN in modeling/build_terrain_tex.py (glTF z is flipped). */
const val SUN_X = 0.55f
const val SUN_Y = 0.72f
const val SUN_Z = 0.42f

/** King of the Hill: the outpost landing pad. */
val HILL = com.meta.spatial.core.Vector3(0f, 0f, 0f)
const val HILL_R = 9.5f
/** Radar reach in metres (the map is a kilometre across). */
const val RADAR_RANGE = 220f
/** Half the side of the map square (metres); the tactical map image covers -MAP_HALF..MAP_HALF. */
const val MAP_HALF = 500f

/**
 * Runs the whole game flow: the main menu, the hangar lobby, joining and hosting over the local
 * network, and the desert match.
 *
 *   start -> hangar + main menu -> (solo | host | join) -> lobby (terminal, roster board, your mech on the pad)
 *         -> start match -> desert map: your mech on your spawn pad, other pilots drawn from their poses
 *
 * Buttons on the menu and terminal only post [Command]s; everything happens here, on the game thread.
 * The host is the authority: it keeps the roster, tells everyone when the match starts and relays poses.
 */
class GameSystem(
    private val context: Context,
    private val rig: PlayerRig,
    private val bay: MechBaySystem,
) : SystemBase() {
  private class Rec(var name: String, var ready: Boolean, var bundle: JSONObject?, var mech: String)

  private val net = Net(context)
  private val roster = LinkedHashMap<Int, Rec>() // host side; id 0 is the host
  @Volatile private var rosterCount = 1
  private val mainQueue = ConcurrentLinkedQueue<() -> Unit>() // results from background threads

  private var lobby: LobbyScene? = null
  private var desert: DesertMap.Loaded? = null
  private val remotes = RemotePlayers { systemManager.findSystem<SceneObjectSystem>() }
  private var menuPanel: Entity? = null
  private var started = false
  private var lastNs = 0L
  private var poseTimer = 0f
  private var serverTimer = 0f
  private var shownPointer = false

  // ---- combat ---------------------------------------------------------------------------------
  private val bots = BotManager { systemManager.findSystem<SceneObjectSystem>() }
  private var hud: Entity? = null
  private var respawnTimer = -1f
  private var spawnList: List<SpawnPoint> = emptyList()
  private var botTimer = 0f
  private var windLoop = 0
  private var hangarLoop = 0
  private var reactorLoop = 0
  private var lastKiller = 0
  private val pickups = Pickups()
  // match rules
  private var clockAcc = 0f
  private var waveActive = false
  private var overTimer = -1f
  private var calloutTimer = 0f
  private var streak = 0
  private var seenKills = 0
  private var alarmTimer = 0f
  private var outOfLives = false
  private val simAuthority get() = !GameState.connected || net.isHost // solo or host runs the bots

  // ---- per frame ------------------------------------------------------------------------------

  override fun execute() {
    val body = Body.avatar() ?: return
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceAtMost(0.1f)
    lastNs = now
    frame(dt, body)
  }

  /** One simulation step of [dt] seconds. Split from [execute] so tests can run the game on a fixed clock. */
  internal fun frame(dt: Float, body: com.meta.spatial.toolkit.AvatarBody) {
    if (!started) {
      started = true
      GameState.stage = Stage.MENU
      enterLobby()
      GameState.menuOpen = true
    }

    Vfx.update(dt)
    Combat.shots.update(dt)
    getScene().getViewerPose().let { Sfx.listen(it.t, it.q * Vector3.Forward) }
    // ambient loops: sounds load in the background, so keep trying until they start
    if (GameState.stage == Stage.MATCH) {
      if (hangarLoop != 0) { Sfx.stop(hangarLoop); hangarLoop = 0 }
      if (windLoop == 0) windLoop = Sfx.loop("loop_wind", 0.3f)
    } else if (hangarLoop == 0) hangarLoop = Sfx.loop("loop_hangar", 0.28f)

    val right = Body.read(body, left = false)
    if (right != null && right.justPressed(VrConfig.MENU_BUTTON)) GameState.send(if (GameState.menuOpen) Command.CloseMenu else Command.OpenMenu)

    while (true) { (mainQueue.poll() ?: break).invoke() }
    while (true) { handle(GameState.poll() ?: break) }
    while (true) { val m = net.poll() ?: break; if (net.isHost) hostMessage(m) else clientMessage(m) }

    if (GameState.browsing) {
      serverTimer += dt
      if (serverTimer > 0.5f) { serverTimer = 0f; GameState.servers = net.servers() }
    }

    bay.brain.players = GameState.players.size.coerceAtLeast(1)
    syncMenuPanel()
    Pointer.menu = menuPanel != null
    Pointer.lobby = GameState.stage != Stage.MATCH
    if (Pointer.any != shownPointer) {
      shownPointer = Pointer.any
      systemManager.findSystem<AvatarSystem>().setShowControllers(shownPointer)
    }

    if (GameState.stage == Stage.MATCH) matchFrame(dt, body)
    else if (!rig.locked) {
      // the hangar has solid props too
      val (px, pz) = Obstacles.push(rig.x, rig.z, 0.35f)
      if (px != rig.x || pz != rig.z) {
        com.mechbuilder.vr.RigMotion.moved(Pose(Vector3(px - rig.x, 0f, pz - rig.z)))
        rig.x = px; rig.z = pz; rig.apply(getScene())
      }
    }
  }

  private fun matchFrame(dt: Float, body: com.meta.spatial.toolkit.AvatarBody) {
    remotes.update(dt)
    // walk on the dunes and around the cover: the view origin follows the terrain
    if (!rig.locked) {
      val (px, pz) = Obstacles.push(rig.x, rig.z, 0.35f)
      val gy = DesertMap.groundY(px, pz)
      if (abs(gy - rig.y) > 0.01f || px != rig.x || pz != rig.z) {
        com.mechbuilder.vr.RigMotion.moved(Pose(Vector3(px - rig.x, gy - rig.y, pz - rig.z)))
        rig.x = px; rig.z = pz; rig.y = gy; rig.apply(getScene())
      }
    }

    val over = overTimer >= 0f
    if (over) {
      overTimer -= dt
      if (overTimer < 0f) { finishMatch(); return }
    }
    updatePickups(dt)
    if (simAuthority && !over) updateRules(dt)

    if (simAuthority && !over) {
      bots.update(dt)
      if (GameState.connected) {
        botTimer += dt
        if (botTimer > 0.066f) { botTimer = 0f; net.broadcast(JSONObject().put("t", "bots").put("b", bots.snapshots())) }
      }
    }
    updateRespawn(dt)
    updateHud(dt)
    updateBeacons(dt)
    updateWeaponHud(dt)
    if (GameState.mode == Mode.KOTH) hillFx(dt)

    // the reactor hum only plays while you sit in the cockpit
    if (bay.seated && reactorLoop == 0) reactorLoop = Sfx.loop("loop_reactor", 0.22f)
    if (!bay.seated && reactorLoop != 0) { Sfx.stop(reactorLoop); reactorLoop = 0 }

    if (!GameState.connected) return
    poseTimer += dt
    if (poseTimer < 0.066f) return
    poseTimer = 0f
    val j = JSONObject().put("t", "pose").put("h", PoseCodec.toJson(getScene().getViewerPose()))
    Body.read(body, left = true)?.let { j.put("l", PoseCodec.toJson(it.pose)) }
    Body.read(body, left = false)?.let { j.put("r", PoseCodec.toJson(it.pose)) }
    bay.mechPoseNow()?.let { j.put("m", PoseCodec.toJson(it)) }
    if (net.isHost) net.broadcast(j.put("id", 0)) else net.sendToHost(j)
  }

  // ---- damage, kills and respawning -------------------------------------------------------------

  private fun nameOf(id: Int): String =
      if (id < 0) GameState.scores[id]?.name ?: bots.byId(id)?.let { "Bot " + it.preset.name } ?: "A bot"
      else GameState.players.firstOrNull { it.id == id }?.name ?: GameState.scores[id]?.name ?: "Pilot"

  private fun teamOf(id: Int) = if (id < 0) com.mechbuilder.vr.combat.teamOfBot(id) else teamOfPlayer(id)

  /** Host or solo: books a kill, then tells everybody the new table. */
  private fun registerKill(victim: Int, by: Int) {
    val m = GameState.scores.toMutableMap()
    val survival = GameState.mode == Mode.SURVIVAL
    val victimName = nameOf(victim)
    // survival keeps bots off the board; their deaths only count as kills for the pilot
    if (!(survival && victim < 0)) m[victim] = (m[victim] ?: Score(victimName, 0, 0, victim < 0)).let { it.copy(deaths = it.deaths + 1) }
    if (by != victim && (m.containsKey(by) || (by >= 0))) m[by] = (m[by] ?: Score(nameOf(by), 0, 0, by < 0)).let { it.copy(kills = it.kills + 1) }
    GameState.scores = m
    if (survival && victim >= 0) {
      val l = GameState.lives.toMutableMap()
      l[victim] = ((l[victim] ?: GameState.SURVIVAL_LIVES) - 1).coerceAtLeast(0)
      GameState.lives = l
    }
    val line = if (by == victim || !m.containsKey(by)) "$victimName was destroyed" else "${nameOf(by)} destroyed $victimName"
    GameState.say(line)
    if (GameState.connected && net.isHost) broadcastScores(line)
    if (GameState.mode == Mode.TEAM && by != victim && teamOf(by) != teamOf(victim)) {
      val t = teamOf(by)
      val ts = GameState.teamScore.toMutableMap(); ts[t] = (ts[t] ?: 0) + 1; GameState.teamScore = ts
      if ((ts[t] ?: 0) >= GameState.TEAM_LIMIT) endMatch("${teamName(t)} TEAM WINS", teamLines() + standings())
      if (GameState.connected && net.isHost) broadcastScores(null)
    }
    if (GameState.mode == Mode.DEATHMATCH && by != victim && (m[by]?.kills ?: 0) >= GameState.killLimit) {
      endMatch("${nameOf(by).uppercase()} WINS", standings())
    }
  }

  private fun teamName(t: Int) = when (t) { TeamIds.RED -> "RED"; TeamIds.BLUE -> "BLUE"; com.mechbuilder.vr.combat.BOT_TEAM -> "BOTS"; else -> nameOf(t - 1).uppercase() }
  private fun teamLines() = GameState.teamScore.entries.sortedByDescending { it.value }.map { "${teamName(it.key)}  ${it.value}" }

  private fun standings(): List<String> =
      GameState.scores.values.sortedWith(compareByDescending<Score> { it.kills }.thenBy { it.deaths })
          .mapIndexed { i, s -> "${i + 1}.  ${s.name}   ${s.kills} kills  ${s.deaths} deaths" }

  private fun broadcastScores(line: String?) {
    val a = JSONArray()
    GameState.scores.forEach { (id, s) -> a.put(JSONObject().put("i", id).put("n", s.name).put("k", s.kills).put("d", s.deaths).put("b", s.bot)) }
    val lives = JSONObject().also { o -> GameState.lives.forEach { (id, n) -> o.put(id.toString(), n) } }
    val ts = JSONObject().also { o -> GameState.teamScore.forEach { (id, n) -> o.put(id.toString(), n) } }
    net.broadcast(JSONObject().put("t", "scores").put("s", a).put("l", lives).put("ts", ts).put("ho", GameState.hillOwner).also { if (line != null) it.put("f", line) })
  }

  private fun vec(v: Vector3) = JSONArray(listOf(v.x.toDouble(), v.y.toDouble(), v.z.toDouble()))
  private fun vecOf(a: JSONArray?): Vector3? = if (a == null || a.length() < 3) null else Vector3(a.getDouble(0).toFloat(), a.getDouble(1).toFloat(), a.getDouble(2).toFloat())

  /** Sends a weapon shot so every other client plays it too (damage is decided by whoever gets hit). */
  private fun announceShot(shooterId: Int, spec: ShotSpec, origin: Vector3, dir: Vector3, homing: Int? = null) {
    if (!GameState.connected) return
    val j = JSONObject().put("t", "shot").put("k", spec.kind).put("o", vec(origin)).put("d", vec(dir)).put("g", spec.damage.toDouble()).put("r", spec.range.toDouble())
        .put("a", spec.ammo.id).put("p", spec.pellets).put("s", spec.spread.toDouble()).put("v", spec.speed.toDouble()).put("c", spec.charge.toDouble()).put("ad", spec.aimDist.toDouble())
    if (homing != null) j.put("h", homing)
    if (net.isHost) net.broadcast(j.put("id", shooterId)) else net.sendToHost(j)
  }

  private fun replayShot(id: Int, j: JSONObject) {
    val o = vecOf(j.optJSONArray("o")) ?: return
    val d = vecOf(j.optJSONArray("d")) ?: return
    val homing = if (j.has("h")) CombatWorld.find(j.optInt("h")) else null
    val spec = ShotSpec(
        j.optString("k", "gun"), j.optDouble("g", 10.0).toFloat(), j.optDouble("r", 100.0).toFloat(), AmmoType.of(j.optString("a", "std")),
        j.optInt("p", 1).coerceIn(1, 16), j.optDouble("s", 0.0).toFloat().coerceIn(0f, 0.3f), j.optDouble("v", 1.0).toFloat().coerceIn(0.3f, 3f),
        j.optDouble("c", 1.0).toFloat().coerceIn(0f, 1f), j.optDouble("ad", 0.0).toFloat().coerceIn(0f, 400f),
    )
    Combat.shots.fire(spec, o, d, Shooter(id, teamOf(id)), homing)
  }

  private fun onLocalDeath(by: Int) {
    lastKiller = by
    streak = 0
    val livesLeft = (GameState.lives[GameState.myId] ?: GameState.SURVIVAL_LIVES) - 1
    outOfLives = GameState.mode == Mode.SURVIVAL && livesLeft <= 0
    respawnTimer = if (outOfLives) -1f else 6f
    HudState.banner = when {
      outOfLives -> "OUT OF LIVES  ·  SPECTATING"
      by == GameState.myId -> "MECH DESTROYED"
      else -> "DESTROYED BY ${nameOf(by).uppercase()}"
    }
    HudState.respawn = if (outOfLives) 0 else 6
    if (!GameState.connected || net.isHost) registerKill(GameState.myId, by)
    if (GameState.connected) {
      val j = JSONObject().put("t", "dead").put("v", GameState.myId).put("by", by)
      if (net.isHost) net.broadcast(j.put("id", 0)) else net.sendToHost(j)
    }
  }

  private fun updateRespawn(dt: Float) {
    if (respawnTimer < 0f) return
    respawnTimer -= dt
    HudState.respawn = kotlin.math.ceil(respawnTimer.coerceAtLeast(0f)).toInt()
    if (respawnTimer > 0f) return
    respawnTimer = -1f
    HudState.respawn = 0
    HudState.banner = ""
    // spawn near the fight but never on top of it, next to teammates when there are any
    val myTeam = teamOfPlayer(GameState.myId)
    val allowed = spawnList.filter { padAllowed(it, Teams.assign[GameState.myId]) }.ifEmpty { spawnList }
    if (allowed.isEmpty()) return
    val foes = CombatWorld.all().filter { it.alive && it.team != myTeam }.map { it.feet() }
    val friends = CombatWorld.all().filter { it.alive && it.team == myTeam && it.id != GameState.myId }.map { it.feet() }
    val pad = allowed[Arena.choosePad(allowed.map { it.pos }, foes, friends)]
    bay.respawn(pad.pos, pad.headingDeg)
    if (GameState.connected) {
      val j = JSONObject().put("t", "respawn").put("m", PoseCodec.toJson(bay.mechPoseNow() ?: Pose(pad.pos)))
      if (net.isHost) net.broadcast(j.put("id", 0)) else net.sendToHost(j)
    }
  }

  // ---- the cockpit display ------------------------------------------------------------------------

  private fun updateHud(dt: Float) {
    val b = bay.body
    val me = GameState.scores[GameState.myId]
    HudState.kills = me?.kills ?: 0
    HudState.deaths = me?.deaths ?: 0
    if (b != null) {
      HudState.hull = if (b.maxTotal > 0f) (b.total / b.maxTotal * 100f).toInt() else 100
      HudState.shield = (b.shield / kotlin.math.max(b.shieldMax, 150f) * 100f).toInt()
      HudState.heat = (bay.brain.heatFraction * 100f).toInt()
      HudState.head = (b.fraction(Zone.HEAD) * 100f).toInt()
      HudState.armL = (b.fraction(Zone.ARM_L) * 100f).toInt()
      HudState.armR = (b.fraction(Zone.ARM_R) * 100f).toInt()
      HudState.legs = (b.fraction(Zone.LEGS) * 100f).toInt()
      HudState.back = (b.fraction(Zone.BACK) * 100f).toInt()
      HudState.core = (b.fraction(Zone.TORSO) * 100f).toInt()
    }
    HudState.speed = bay.speedNow.toInt()
    HudState.hitFlash = (HudState.hitFlash - dt * 1.6f).coerceAtLeast(0f)
    HudState.coolant = kotlin.math.ceil(bay.brain.coolantTime).toInt()
    if (calloutTimer > 0f) { calloutTimer -= dt; if (calloutTimer <= 0f) HudState.callout = "" }
    val mm = GameState.clock / 60; val ss = GameState.clock % 60
    val clock = "%d:%02d".format(mm, ss)
    HudState.top = when (GameState.mode) {
      Mode.DEATHMATCH -> "DEATHMATCH  $clock   first to ${GameState.killLimit}"
      Mode.TEAM -> "RED ${GameState.teamScore[TeamIds.RED] ?: 0} : ${GameState.teamScore[TeamIds.BLUE] ?: 0} BLUE   $clock   you: ${if (teamOfPlayer(GameState.myId) == TeamIds.RED) "RED" else "BLUE"}"
      Mode.KOTH -> {
        val mine = GameState.teamScore[teamOfPlayer(GameState.myId)] ?: 0
        val lead = GameState.teamScore.values.maxOrNull() ?: 0
        val who = when (GameState.hillOwner) { 0 -> "empty"; -1 -> "CONTESTED"; teamOfPlayer(GameState.myId) -> "YOURS"; else -> teamName(GameState.hillOwner) }
        "HILL: $who   you $mine / lead $lead   $clock"
      }
      Mode.SURVIVAL -> {
        val lives = GameState.lives[GameState.myId] ?: GameState.SURVIVAL_LIVES
        val left = CombatWorld.all().count { it.alive && it.team == BOT_TEAM }
        if (waveActive || (!simAuthority && left > 0)) "WAVE ${GameState.wave}   $left bots left   lives $lives" else "WAVE ${GameState.wave + 1} in $clock   lives $lives"
      }
    }
    // kill streaks
    if (HudState.kills > seenKills) {
      streak += HudState.kills - seenKills
      when (streak) {
        2 -> callout("DOUBLE KILL")
        3 -> callout("TRIPLE KILL")
        5 -> callout("UNSTOPPABLE")
        8 -> callout("WAR MACHINE")
      }
      if (streak >= 2) Sfx.play("power_up", null, 0.7f, pitch = 1.2f + 0.1f * streak.coerceAtMost(5))
    }
    seenKills = HudState.kills
    // low hull alarm
    if (b != null && bay.seated && b.alive && b.coreFraction < 0.3f) {
      alarmTimer -= dt
      if (alarmTimer <= 0f) { alarmTimer = 1.3f; Sfx.play("warn", null, 0.45f) }
    }

    val dead = bay.isWrecked
    val show = bay.seated || dead || GameState.resultTitle.isNotEmpty()
    if (show && hud == null) {
      hud = Entity.createPanelEntity(R.id.hud_panel, Transform(Pose(Vector3(0f, -50f, 0f))))
    } else if (!show && hud != null) {
      hud?.destroy(); hud = null
    }
    val h = hud ?: return
    val head = getScene().getViewerPose()
    val pos = if (dead || !bay.seated) {
      val look = head.q * Vector3.Forward
      val len = kotlin.math.sqrt(look.x * look.x + look.z * look.z).coerceAtLeast(0.05f)
      Vector3(head.t.x + look.x / len * 1.6f, head.t.y - 0.1f, head.t.z + look.z / len * 1.6f)
    } else bay.hudPose() ?: return
    h.setComponent(Transform(Pose(pos, Quaternion.lookRotationAroundY(pos - head.t))))
  }

  // ---- readability: friend/foe beacons, the hill, weapon read-outs and radar ------------------------

  private val beacons = HashMap<Int, Entity>()
  private var beaconTimer = 0f

  /** A small coloured light over every other mech: blue for allies, red for enemy pilots, orange for enemy bots. */
  private fun updateBeacons(dt: Float) {
    val myTeam = teamOfPlayer(GameState.myId)
    val seen = HashSet<Int>()
    for (t in CombatWorld.all()) {
      if (t.id == GameState.myId || !t.alive) continue
      seen += t.id
      val col = when {
        t.team == myTeam -> com.meta.spatial.core.Color4(0.25f, 0.6f, 1f, 1f)
        t.id < 0 -> com.meta.spatial.core.Color4(1f, 0.55f, 0.1f, 1f)
        else -> com.meta.spatial.core.Color4(1f, 0.15f, 0.12f, 1f)
      }
      val e = beacons.getOrPut(t.id) {
        Entity.create(listOf(
            com.meta.spatial.toolkit.Mesh("mesh://sphere".toUri(), hittable = com.meta.spatial.toolkit.MeshCollision.NoCollision),
            com.meta.spatial.toolkit.Sphere(1f), com.meta.spatial.toolkit.Scale(Vector3(0.28f, 0.28f, 0.28f)),
            com.meta.spatial.toolkit.Material().apply { baseColor = col; unlit = true }, Transform(Pose(Vector3(0f, -100f, 0f))),
        ))
      }
      val top = ((t as? MechBody)?.aimPoint ?: t.feet()).add(Vector3(0f, 3.4f, 0f))
      e.setComponent(Transform(Pose(top)))
      e.setComponent(com.meta.spatial.toolkit.Material().apply { baseColor = col; unlit = true })
    }
    beacons.keys.filter { it !in seen }.forEach { beacons.remove(it)?.destroy() }
  }

  private var hillT = 0f
  private fun hillFx(dt: Float) {
    hillT += dt
    if (hillT < 0.2f) return
    hillT = 0f
    val mine = teamOfPlayer(GameState.myId)
    val col = when (GameState.hillOwner) {
      0 -> com.meta.spatial.core.Color4(0.9f, 0.9f, 0.9f, 1f)
      -1 -> com.meta.spatial.core.Color4(1f, 0.85f, 0.2f, 1f)
      mine -> com.meta.spatial.core.Color4(0.3f, 1f, 0.4f, 1f)
      else -> com.meta.spatial.core.Color4(1f, 0.2f, 0.15f, 1f)
    }
    val gy = com.mechbuilder.vr.mech.Ground.y(HILL.x, HILL.z) + 0.5f
    Vfx.beam(Vector3(HILL.x, gy, HILL.z), Vector3(HILL.x, gy + 40f, HILL.z), col, 0.35f, 0.25f)
    for (k in 0 until 12) {
      val a = (k / 12f) * 6.283f + hillT
      Vfx.glint(Vector3(HILL.x + HILL_R * kotlin.math.cos(a), gy, HILL.z + HILL_R * kotlin.math.sin(a)), col)
    }
  }

  private var radarT = 0f
  private fun updateWeaponHud(dt: Float) {
    val br = bay.brain
    fun line(slot: com.mechbuilder.vr.mech.Slot, tag: String): String? {
      val (left, size) = br.ammoOf(slot) ?: return null
      val rl = br.reloadingOf(slot)
      val ch = br.chargeOf(slot)
      return when {
        rl > 0f -> "$tag  RELOAD ${"%.1f".format(rl)}"
        ch > 0f -> "$tag  CHARGE ${(ch * 100).toInt()}%"
        size <= 0 -> "$tag  ∞"
        else -> "$tag  $left/$size"
      }
    }
    HudState.ammo = listOfNotNull(
        line(com.mechbuilder.vr.mech.Slot.WEAPON_L, "L"), line(com.mechbuilder.vr.mech.Slot.WEAPON_R, "R"),
        line(com.mechbuilder.vr.mech.Slot.SHOULDER_L, "SL"), line(com.mechbuilder.vr.mech.Slot.SHOULDER_R, "SR"), line(com.mechbuilder.vr.mech.Slot.BACK, "BK"),
    )
    HudState.dash = if (bay.dashCooldown <= 0f) "DASH ready" else "DASH ${"%.0f".format(kotlin.math.ceil(bay.dashCooldown))}"
    HudState.sprint = if (bay.sprinting) "OVERDRIVE" else ""
    HudState.flares = if (bay.flareCooldown <= 0f) "FLARES ready" else "FLARES ${"%.0f".format(kotlin.math.ceil(bay.flareCooldown))}"
    HudState.missileWarn = Combat.shots.isTargeted(GameState.myId)
    radarT += dt
    if (radarT < 0.2f) return
    radarT = 0f
    // radar: everything within RADAR_RANGE, rotated so up is where the mech faces
    val p = bay.mechPoseNow() ?: return
    val f = p.q * Vector3.Forward
    val len = kotlin.math.sqrt(f.x * f.x + f.z * f.z).coerceAtLeast(1e-3f)
    val fx = f.x / len; val fz = f.z / len
    val myTeam = teamOfPlayer(GameState.myId)
    val blips = ArrayList<Blip>()
    for (t in CombatWorld.all()) {
      if (t.id == GameState.myId || !t.alive) continue
      val q = t.feet()
      val dx = q.x - p.t.x; val dz = q.z - p.t.z
      val ahead = dx * fx + dz * fz
      val right = dx * fz - dz * fx
      val r = RADAR_RANGE
      if (kotlin.math.abs(ahead) > r || kotlin.math.abs(right) > r) continue
      blips += Blip(right / r, ahead / r, if (t.team == myTeam) 0 else if (t.id < 0) 2 else 1)
    }
    if (GameState.mode == Mode.KOTH) {
      val dx = HILL.x - p.t.x; val dz = HILL.z - p.t.z
      blips += Blip(((dx * fz - dz * fx) / RADAR_RANGE).coerceIn(-1f, 1f), ((dx * fx + dz * fz) / RADAR_RANGE).coerceIn(-1f, 1f), 3)
    }
    HudState.blips = blips
    // where am I: district name, compass heading, warning near the edge of the play area
    val hdg = ((Math.toDegrees(kotlin.math.atan2(fx.toDouble(), fz.toDouble())).toInt() % 360) + 360) % 360
    val pts = arrayOf("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    HudState.zone = "${Arena.zoneAt(p.t.x, p.t.z)}   ${pts[((hdg + 22) / 45) % 8]} ${"%03d".format(hdg)}°"
    HudState.edge = kotlin.math.hypot(p.t.x, p.t.z) > Arena.radius - 30f
    // tactical map marks: map x = SDK x, map y (down = south) = -SDK z, over the 1 km square
    if (HudState.mapOpen) {
      fun mu(x: Float) = ((x + DesertMap.half) / (2 * DesertMap.half)).coerceIn(0f, 1f)
      fun mv(z: Float) = ((-z + DesertMap.half) / (2 * DesertMap.half)).coerceIn(0f, 1f)
      val marks = ArrayList<Blip>()
      for (t in CombatWorld.all()) {
        if (t.id == GameState.myId || !t.alive) continue
        val q = t.feet()
        val friend = t.team == myTeam
        if (!friend && kotlin.math.hypot(q.x - p.t.x, q.z - p.t.z) > RADAR_RANGE) continue
        marks += Blip(mu(q.x), mv(q.z), if (friend) 0 else if (t.id < 0) 2 else 1)
      }
      for (i in 0 until pickups.size) { val q = pickups.pos(i) ?: continue; if (pickups.isUp(i)) marks += Blip(mu(q.x), mv(q.z), 4) }
      if (GameState.mode == Mode.KOTH) marks += Blip(mu(HILL.x), mv(HILL.z), 3)
      HudState.mapMarks = marks
      HudState.mapMe = Triple(mu(p.t.x), mv(p.t.z), hdg.toFloat())
    }
  }

  private fun sendFlares(id: Int, at: Vector3, fwd: Vector3) {
    if (!GameState.connected) return
    val j = JSONObject().put("t", "fl").put("p", vec(at)).put("f", vec(fwd))
    if (net.isHost) net.broadcast(j.put("id", id)) else net.sendToHost(j)
  }

  private fun callout(text: String, seconds: Float = 2.5f) {
    HudState.callout = text
    calloutTimer = seconds
  }

  // ---- match rules: clock, waves, the end -------------------------------------------------------

  private fun updateRules(dt: Float) {
    clockAcc += dt
    if (clockAcc < 1f) return
    clockAcc -= 1f
    GameState.clock = (GameState.clock - 1).coerceAtLeast(0)
    when (GameState.mode) {
      Mode.DEATHMATCH -> if (GameState.clock <= 0) {
        val top = GameState.scores.values.maxByOrNull { it.kills }
        endMatch(if (top != null) "${top.name.uppercase()} WINS" else "TIME", standings())
      }
      Mode.TEAM -> if (GameState.clock <= 0) {
        val top = GameState.teamScore.maxByOrNull { it.value }
        val tie = GameState.teamScore.values.distinct().size <= 1
        endMatch(if (tie || top == null) "DRAW" else "${teamName(top.key)} TEAM WINS", teamLines() + standings())
      }
      Mode.KOTH -> {
        // whoever stands on the pad alone scores a point a second
        val inside = CombatWorld.all().filter { it.alive && kotlin.math.hypot(it.feet().x - HILL.x, it.feet().z - HILL.z) < HILL_R }.map { it.team }.toSet()
        GameState.hillOwner = when (inside.size) { 0 -> 0; 1 -> inside.first(); else -> -1 }
        if (inside.size == 1) {
          val t = inside.first()
          val ts = GameState.teamScore.toMutableMap(); ts[t] = (ts[t] ?: 0) + 1; GameState.teamScore = ts
          if ((ts[t] ?: 0) >= GameState.HILL_LIMIT) endMatch("${teamName(t)} HOLDS THE HILL", teamLines())
        }
        if (GameState.clock <= 0) {
          val top = GameState.teamScore.maxByOrNull { it.value }
          endMatch(if (top == null) "NOBODY HELD IT" else "${teamName(top.key)} WINS", teamLines())
        }
        if (GameState.connected && net.isHost) broadcastScores(null)
      }
      Mode.SURVIVAL -> {
        if (waveActive && bots.aliveCount == 0 && bots.bots.none { it.alive }) {
          waveActive = false
          GameState.clock = 12
          callout("WAVE ${GameState.wave} CLEARED", 3f)
          Sfx.play("match_start", null, 0.8f, pitch = 1.2f)
          pickups.resetAll(); for (i in 0 until pickups.size) sendPickup(i, true, -99)
          broadcastRaw("callout", "WAVE ${GameState.wave} CLEARED")
        } else if (!waveActive && GameState.clock <= 0) {
          startWave(GameState.wave + 1)
        }
        // everyone out of lives and wrecked: game over
        val pilots = GameState.players.map { it.id }.ifEmpty { listOf(GameState.myId) }
        if (pilots.all { (GameState.lives[it] ?: 1) <= 0 } && pilots.all { id -> CombatWorld.find(id)?.alive != true }) {
          endMatch("OVERRUN ON WAVE ${GameState.wave}", listOf("Waves cleared: ${(GameState.wave - 1).coerceAtLeast(0)}") + standings())
        }
      }
    }
    if (GameState.connected && net.isHost) net.broadcast(JSONObject().put("t", "clock").put("c", GameState.clock).put("w", GameState.wave).put("wa", waveActive))
  }

  /** Survival: a bigger, tougher group each wave, coming in from pads about 110 m from the pilots. */
  private fun startWave(n: Int) {
    GameState.wave = n
    waveActive = true
    val count = (1 + n).coerceAtMost(7)
    val skill = BotSkill.values()[GameState.skill.coerceIn(0, 2)]
    val bonus = ((n - 1) * 0.08f).coerceAtMost(1f)
    val pilots = CombatWorld.all().filter { it.alive && it.team != BOT_TEAM }.map { it.feet() }
    // on the big map the farthest pads are half a kilometre away: come in from pads about 110 m out instead
    val pads = spawnList.sortedBy { sp -> kotlin.math.abs((pilots.minOfOrNull { kotlin.math.hypot(it.x - sp.pos.x, it.z - sp.pos.z) } ?: 110f) - 110f) }
    val rnd = java.util.Random(n * 977L)
    for (i in 0 until count) {
      // light bots early, heavies join from wave 3
      val pool = if (n < 3) listOf(0, 1, 0, 1, 3) else listOf(0, 1, 2, 3, 4)
      val pad = pads[i % pads.size.coerceAtLeast(1)]
      val off = Vector3((rnd.nextFloat() - 0.5f) * 6f, 0f, (rnd.nextFloat() - 0.5f) * 6f)
      bots.add(pool[rnd.nextInt(pool.size)], Vector3(pad.pos.x + off.x, pad.pos.y, pad.pos.z + off.z) to pad.headingDeg, skill, false, bonus)
    }
    callout("WAVE $n", 3f)
    Sfx.play("match_start", null, 1f)
    broadcastRaw("callout", "WAVE $n")
  }

  private fun broadcastRaw(type: String, text: String) {
    if (GameState.connected && net.isHost) net.broadcast(JSONObject().put("t", type).put("x", text))
  }

  /** Host or solo: the match is decided. Everyone sees the result for a few seconds, then goes back to the hangar. */
  private fun endMatch(title: String, lines: List<String>) {
    if (overTimer >= 0f) return
    showResult(title, lines)
    if (GameState.connected && net.isHost) net.broadcast(JSONObject().put("t", "over").put("title", title).put("lines", JSONArray(lines)))
  }

  /** Career reward for this pilot, from the final scoreboard and the way the headline reads. */
  private fun payoutLines(title: String): List<String> {
    val mine = GameState.scores[GameState.myId]
    val myTeam = com.mechbuilder.vr.combat.Teams.assign[GameState.myId]
    val up = title.uppercase()
    val won = when (GameState.mode) {
      Mode.SURVIVAL -> false
      Mode.TEAM, Mode.KOTH -> myTeam != null && up.startsWith(teamName(myTeam))
      else -> up == "${GameState.name.uppercase()} WINS"
    } || up == "${GameState.name.uppercase()} WINS"
    val waves = if (GameState.mode == Mode.SURVIVAL) (GameState.wave - 1).coerceAtLeast(0) else 0
    return com.mechbuilder.vr.career.Profile.award(mine?.kills ?: 0, mine?.deaths ?: 0, won, waves, GameState.mode.name, GameState.map).lines()
  }

  private fun showResult(title: String, lines: List<String>) {
    GameState.resultTitle = title
    GameState.resultLines = payoutLines(title) + lines
    overTimer = 12f
    Sfx.play("match_start", null, 1f, pitch = 0.8f)
  }

  private fun finishMatch() {
    overTimer = -1f
    when {
      GameState.connected && net.isHost -> { net.broadcast(JSONObject().put("t", "end")); enterLobby() }
      GameState.connected -> {} // the host sends "end"
      else -> { enterLobby(); soloRoster() }
    }
  }

  // ---- pickups ------------------------------------------------------------------------------------

  private fun updatePickups(dt: Float) {
    val back = pickups.update(dt, simAuthority)
    for (i in back) { pickups.set(i, true); sendPickup(i, true, -99) }
    if (!simAuthority) return
    // who is standing on a crate: the local mech, the bots, and other pilots' mechs as last reported
    for (t in CombatWorld.all()) {
      if (!t.alive) continue
      val mb = t as? MechBody ?: continue
      val i = pickups.inReach(mb.pose.t)
      if (i < 0) continue
      pickups.set(i, false)
      giveLocal(i, t.id)
      sendPickup(i, false, t.id)
    }
  }

  private fun sendPickup(i: Int, up: Boolean, by: Int) {
    if (GameState.connected && net.isHost) net.broadcast(JSONObject().put("t", "pk").put("i", i).put("a", if (up) 1 else 0).put("by", by))
  }

  /** Applies a crate's effect to whoever took it, if that mech is simulated here. */
  private fun giveLocal(i: Int, id: Int) {
    val kind = pickups.kind(i)
    if (id == GameState.myId) {
      val b = bay.body ?: return
      when (kind) {
        "repair" -> b.heal(0.45f)
        "coolant" -> { bay.brain.cool(10f); bay.brain.refillAmmo() }
        else -> b.boostShield(220f)
      }
      callout("+ ${Pickups.label(kind).uppercase()}")
    } else if (id < 0) {
      val bot = bots.byId(id) ?: return
      when (kind) { "repair" -> bot.heal(0.45f); "coolant" -> bot.heal(0.12f); else -> bot.boostShield(220f) }
    }
  }

  // ---- the menu panel -------------------------------------------------------------------------

  private fun syncMenuPanel() {
    val open = GameState.menuOpen
    if (open && menuPanel == null) {
      val head = getScene().getViewerPose()
      val look = head.q * Vector3.Forward
      val len = kotlin.math.sqrt(look.x * look.x + look.z * look.z)
      val fx = if (len > 0.05f) look.x / len else 0f
      val fz = if (len > 0.05f) look.z / len else 1f
      val pos = Vector3(head.t.x + fx * 1.6f, head.t.y - 0.05f, head.t.z + fz * 1.6f)
      menuPanel = Entity.createPanelEntity(
          R.id.main_menu_panel,
          Transform(Pose(pos, Quaternion.lookRotationAroundY(pos - head.t))),
          Grabbable(type = GrabbableType.PIVOT_Y),
      )
    } else if (!open && menuPanel != null) {
      menuPanel?.destroy()
      menuPanel = null
    }
  }

  // ---- commands from the buttons ----------------------------------------------------------------

  private fun myInfo(): PlayerInfo {
    val bp = BayState.blueprint
    return PlayerInfo(GameState.myId, GameState.name, true, bp.name, true, bp.paint.primary, bp.paint.secondary, bp.paint.accent)
  }

  private fun soloRoster() {
    GameState.myId = 0
    GameState.players = listOf(myInfo())
  }

  private fun handle(c: Command) {
    when (c) {
      Command.Solo -> {
        if (GameState.stage == Stage.MATCH) enterLobby()
        leaveNetwork()
        GameState.stage = Stage.LOBBY
        GameState.menuOpen = false
        GameState.status = "Walk to the terminal and press START MATCH when your mech is ready."
        soloRoster()
      }
      Command.Host -> hostGame()
      is Command.Join -> joinGame(c.address, c.port)
      Command.Leave -> {
        leaveNetwork()
        GameState.status = "Left the lobby."
        if (GameState.stage == Stage.MATCH) enterLobby()
        soloRoster()
      }
      Command.ToggleReady -> {
        if (!GameState.connected || GameState.isHost) return
        GameState.myReady = !GameState.myReady
        net.sendToHost(JSONObject().put("t", "ready").put("v", GameState.myReady).put("bundle", BlueprintBundle.toJson(BayState.blueprint)))
      }
      Command.StartMatch -> startRequested()
      Command.EndMatch -> {
        when {
          GameState.connected && GameState.isHost -> { net.broadcast(JSONObject().put("t", "end")); enterLobby() }
          GameState.connected -> { leaveNetwork(); enterLobby(); soloRoster() }
          else -> { enterLobby(); soloRoster() }
        }
        GameState.menuOpen = false
      }
      Command.Browse -> {
        net.startBrowsing()
        GameState.browsing = true
        GameState.servers = net.servers()
        GameState.status = ""
      }
      Command.StopBrowse -> { net.stopBrowsing(); GameState.browsing = false; GameState.servers = emptyList() }
      Command.OpenBay -> { BayState.wantsPanel = true; GameState.menuOpen = false }
      Command.OpenMenu -> GameState.menuOpen = true
      Command.CloseMenu -> GameState.menuOpen = false
      is Command.SetMode -> {
        if (GameState.connected && !GameState.isHost) return
        GameState.mode = c.mode
        if (GameState.connected) broadcastLobby()
      }
      is Command.SetSkill -> {
        if (GameState.connected && !GameState.isHost) return
        GameState.skill = c.skill.coerceIn(0, 2)
        if (GameState.connected) broadcastLobby()
      }
      is Command.SetBots -> {
        if (GameState.connected && !GameState.isHost) return
        GameState.botCount = c.n.coerceIn(0, GameState.MAX_BOTS)
        if (GameState.connected) broadcastLobby()
      }
      is Command.PickMap -> {
        if (GameState.connected && !GameState.isHost) return
        if (GameState.MAPS.none { it.first == c.id }) return // only maps that ship with the game
        GameState.map = c.id
        if (GameState.connected) broadcastLobby()
      }
    }
  }

  private fun leaveNetwork() {
    net.stop()
    roster.clear()
    rosterCount = 1
    GameState.connected = false
    GameState.connecting = false
    GameState.isHost = true
    GameState.myReady = false
    GameState.myId = 0
  }

  private fun hostGame() {
    if (GameState.stage == Stage.MATCH) enterLobby()
    leaveNetwork()
    net.stopBrowsing(); GameState.browsing = false; GameState.servers = emptyList()
    if (!net.startHost()) { GameState.status = "Could not start hosting. Is Wi-Fi on?"; return }
    GameState.connected = true
    GameState.isHost = true
    GameState.myId = 0
    GameState.stage = Stage.LOBBY
    roster[0] = Rec(GameState.name, true, null, BayState.blueprint.name)
    rosterCount = 1
    net.beaconInfo = {
      JSONObject().put("name", "${GameState.name}'s game").put("players", rosterCount).put("max", NetConfig.MAX_PLAYERS)
          .put("map", GameState.mapLabel).put("state", if (GameState.stage == Stage.MATCH) "in match" else "lobby")
    }
    val ip = net.localAddress()
    GameState.status = "Hosting" + (if (ip != null) ". Friends can type  $ip" else "")
    broadcastLobby()
    GameState.menuOpen = false
  }

  private fun joinGame(address: String, port: Int) {
    if (GameState.connecting) return
    if (GameState.stage == Stage.MATCH) enterLobby()
    leaveNetwork()
    GameState.connecting = true
    GameState.status = "Connecting to $address ..."
    net.join(address, port) { ok ->
      mainQueue.add {
        GameState.connecting = false
        if (ok) {
          net.stopBrowsing(); GameState.browsing = false; GameState.servers = emptyList()
          GameState.connected = true
          GameState.isHost = false
          GameState.stage = Stage.LOBBY
          GameState.status = "Connected. Press READY at the terminal when your mech is set."
          net.sendToHost(JSONObject().put("t", "hello").put("name", GameState.name).put("bundle", BlueprintBundle.toJson(BayState.blueprint)))
          GameState.menuOpen = false
        } else {
          GameState.status = "Could not reach $address. Same Wi-Fi? Is the host in the lobby?"
        }
      }
    }
  }

  private fun startRequested() {
    if (GameState.stage != Stage.LOBBY) return // already in a match, or still on the title menu
    if (GameState.connected && !GameState.isHost) return
    if (!GameState.connected) {
      val teams = planTeams(listOf(0))
      startMatch(planSpawns(listOf(0), teams), emptyMap(), -1, teams)
      return
    }
    if (!GameState.allReady) { GameState.status = "Not everyone is ready yet."; return }
    roster[0]?.let { it.bundle = BlueprintBundle.toJson(BayState.blueprint) }
    val teams = planTeams(roster.keys.toList())
    val spawns = planSpawns(roster.keys.toList(), teams)
    val bundles = HashMap<Int, JSONObject?>()
    roster.forEach { (id, r) -> bundles[id] = r.bundle }
    val spawnJson = JSONObject().also { o -> spawns.forEach { (id, i) -> o.put(id.toString(), i) } }
    val bundleJson = JSONArray().also { a -> bundles.forEach { (id, b) -> if (b != null) a.put(JSONObject().put("id", id).put("b", b)) } }
    net.broadcast(JSONObject().put("t", "start").put("map", GameState.map).put("spawns", spawnJson).put("bundles", bundleJson)
        .put("mode", GameState.mode.name).put("skill", GameState.skill).put("kl", GameState.killLimit)
        .put("bots", GameState.botCount)
        .put("teams", JSONObject().also { o -> teams.forEach { (id, t) -> o.put(id.toString(), t) } }))
    startMatch(spawns, bundles, -1, teams)
  }

  // ---- host and client messages -----------------------------------------------------------------

  /** Messages come from other devices: a malformed one is dropped, never allowed to take the game down. */
  private fun hostMessage(m: NetMessage) {
    try { hostMessageChecked(m) } catch (e: Exception) { android.util.Log.w("MechVR", "bad ${m.type} from ${m.from}: $e") }
  }

  private fun clientMessage(m: NetMessage) {
    try { clientMessageChecked(m) } catch (e: Exception) { android.util.Log.w("MechVR", "bad ${m.type} from host: $e") }
  }

  private fun validMap(id: String) = GameState.MAPS.any { it.first == id }

  private fun hostMessageChecked(m: NetMessage) {
    when (m.type) {
      "hello" -> {
        if (GameState.stage == Stage.MATCH) { net.sendTo(m.from, JSONObject().put("t", "busy")); return }
        if (roster.size >= NetConfig.MAX_PLAYERS) { net.sendTo(m.from, JSONObject().put("t", "busy")); return }
        val b = m.json.optJSONObject("bundle")
        roster[m.from] = Rec(m.json.optString("name", "Pilot").take(14).ifBlank { "Pilot" }, false, b, mechName(b))
        rosterCount = roster.size
        net.sendTo(m.from, JSONObject().put("t", "welcome").put("id", m.from))
        broadcastLobby()
      }
      "ready" -> roster[m.from]?.let { r ->
        r.ready = m.json.optBoolean("v")
        m.json.optJSONObject("bundle")?.let { r.bundle = it; r.mech = mechName(it) }
        broadcastLobby()
      }
      "pose" -> {
        if (GameState.stage != Stage.MATCH) return
        remotes.applyPose(m.from, m.json)
        net.broadcast(m.json.put("id", m.from), except = m.from)
      }
      "shot" -> {
        if (GameState.stage != Stage.MATCH) return
        replayShot(m.from, m.json)
        net.broadcast(m.json.put("id", m.from), except = m.from)
      }
      "fl" -> {
        if (GameState.stage != Stage.MATCH) return
        val at = vecOf(m.json.optJSONArray("p")) ?: return
        Combat.shots.flares(m.from, at, vecOf(m.json.optJSONArray("f")) ?: Vector3(0f, 0f, 1f))
        net.broadcast(m.json.put("id", m.from), except = m.from)
      }
      "dead" -> {
        if (GameState.stage != Stage.MATCH) return
        val v = m.from // a pilot can only report their own mech going down
        remotes.kill(v)
        registerKill(v, m.json.optInt("by", v))
        net.broadcast(m.json.put("id", m.from), except = m.from)
      }
      "respawn" -> {
        if (GameState.stage != Stage.MATCH) return
        remotes.revive(m.from, PoseCodec.fromJson(m.json.optJSONArray("m")))
        net.broadcast(m.json.put("id", m.from), except = m.from)
      }
      "_closed" -> {
        val r = roster.remove(m.from) ?: return
        rosterCount = roster.size
        remotes.remove(m.from)
        GameState.status = "${r.name} left."
        broadcastLobby()
      }
    }
  }

  private fun clientMessageChecked(m: NetMessage) {
    when (m.type) {
      "welcome" -> GameState.myId = m.json.optInt("id")
      "busy" -> { leaveNetwork(); soloRoster(); GameState.status = "That game is full or already in a match." }
      "lobby" -> {
        val arr = m.json.optJSONArray("players") ?: return
        val list = ArrayList<PlayerInfo>()
        for (i in 0 until arr.length()) {
          val o = arr.getJSONObject(i)
          list += PlayerInfo(o.optInt("id"), o.optString("name"), o.optBoolean("ready"), o.optString("mech"), o.optBoolean("host"), o.optInt("p"), o.optInt("s"), o.optInt("a"))
        }
        GameState.players = list
        m.json.optString("map", GameState.map).takeIf { validMap(it) }?.let { GameState.map = it }
        GameState.botCount = m.json.optInt("bots", GameState.botCount).coerceIn(0, GameState.MAX_BOTS)
        runCatching { GameState.mode = Mode.valueOf(m.json.optString("mode", GameState.mode.name)) }
        GameState.skill = m.json.optInt("skill", GameState.skill).coerceIn(0, 2)
        list.firstOrNull { it.id == GameState.myId }?.let { GameState.myReady = it.ready }
      }
      "start" -> {
        if (GameState.stage == Stage.MATCH) return // already in this match
        val spawns = HashMap<Int, Int>()
        m.json.optJSONObject("spawns")?.let { o -> o.keys().forEach { k -> spawns[k.toInt()] = o.getInt(k) } }
        val bundles = HashMap<Int, JSONObject?>()
        m.json.optJSONArray("bundles")?.let { a -> for (i in 0 until a.length()) { val o = a.getJSONObject(i); bundles[o.getInt("id")] = o.optJSONObject("b") } }
        m.json.optString("map", GameState.map).takeIf { validMap(it) }?.let { GameState.map = it }
        runCatching { GameState.mode = Mode.valueOf(m.json.optString("mode", "DEATHMATCH")) }
        GameState.skill = m.json.optInt("skill", GameState.skill).coerceIn(0, 2)
        GameState.killLimit = m.json.optInt("kl", GameState.killLimit).coerceIn(1, 100)
        GameState.botCount = m.json.optInt("bots", GameState.botCount).coerceIn(0, GameState.MAX_BOTS)
        val teams = HashMap<Int, Int>()
        m.json.optJSONObject("teams")?.let { o -> o.keys().forEach { k -> teams[k.toInt()] = o.getInt(k) } }
        startMatch(spawns, bundles, -1, teams)
      }
      "end" -> { enterLobby(); GameState.myReady = false }
      "pose" -> remotes.applyPose(m.json.optInt("id", -1), m.json)
      "bots" -> { val a = m.json.optJSONArray("b") ?: return; for (i in 0 until a.length()) remotes.applyBot(a.getJSONObject(i)) }
      "shot" -> replayShot(m.json.optInt("id", -1), m.json)
      "fl" -> { val at = vecOf(m.json.optJSONArray("p")) ?: return; Combat.shots.flares(m.json.optInt("id", -1), at, vecOf(m.json.optJSONArray("f")) ?: Vector3(0f, 0f, 1f)) }
      "dead" -> { val v = m.json.optInt("v", -1); if (v != GameState.myId) remotes.kill(v) }
      "respawn" -> remotes.revive(m.json.optInt("id", -1), PoseCodec.fromJson(m.json.optJSONArray("m")))
      "clock" -> { GameState.clock = m.json.optInt("c"); GameState.wave = m.json.optInt("w"); waveActive = m.json.optBoolean("wa") }
      "callout" -> { callout(m.json.optString("x"), 3f); Sfx.play("match_start", null, 0.8f) }
      "over" -> {
        val a = m.json.optJSONArray("lines")
        showResult(m.json.optString("title"), (0 until (a?.length() ?: 0)).map { a!!.getString(it) })
      }
      "pk" -> {
        val i = m.json.optInt("i"); val up = m.json.optInt("a") == 1
        pickups.set(i, up)
        if (!up && m.json.optInt("by") == GameState.myId) giveLocal(i, GameState.myId)
      }
      "scores" -> {
        m.json.optJSONObject("l")?.let { o -> GameState.lives = o.keys().asSequence().associate { it.toInt() to o.getInt(it) } }
        m.json.optJSONObject("ts")?.let { o -> GameState.teamScore = o.keys().asSequence().associate { it.toInt() to o.getInt(it) } }
        GameState.hillOwner = m.json.optInt("ho", GameState.hillOwner)
        val a = m.json.optJSONArray("s") ?: return
        val t = LinkedHashMap<Int, Score>()
        for (i in 0 until a.length()) { val o = a.getJSONObject(i); t[o.getInt("i")] = Score(o.optString("n"), o.optInt("k"), o.optInt("d"), o.optBoolean("b")) }
        GameState.scores = t
        m.json.optString("f", "").takeIf { it.isNotEmpty() }?.let { GameState.say(it) }
      }
      "_closed" -> {
        leaveNetwork()
        GameState.status = "Lost the connection to the host."
        if (GameState.stage == Stage.MATCH) enterLobby()
        soloRoster()
      }
    }
  }

  private fun mechName(bundle: JSONObject?) = bundle?.optJSONObject("bp")?.optString("name", "Mech") ?: "Mech"

  private fun broadcastLobby() {
    roster[0]?.let { it.name = GameState.name; it.mech = BayState.blueprint.name }
    val colours = HashMap<Int, IntArray>()
    roster.forEach { (id, r) ->
      val p = (if (id == 0) BayState.blueprint else r.bundle?.let { BlueprintBundle.fromJson(it) })?.paint
      colours[id] = intArrayOf(p?.primary ?: 0xFFF87010.toInt(), p?.secondary ?: 0xFF333B47.toInt(), p?.accent ?: 0xFFFACC1A.toInt())
    }
    val arr = JSONArray()
    val infos = ArrayList<PlayerInfo>()
    roster.forEach { (id, r) ->
      val c = colours[id]!!
      arr.put(JSONObject().put("id", id).put("name", r.name).put("ready", r.ready).put("mech", r.mech).put("host", id == 0).put("p", c[0]).put("s", c[1]).put("a", c[2]))
      infos += PlayerInfo(id, r.name, r.ready, r.mech, id == 0, c[0], c[1], c[2])
    }
    GameState.players = infos
    net.broadcast(JSONObject().put("t", "lobby").put("players", arr).put("map", GameState.map).put("bots", GameState.botCount)
        .put("mode", GameState.mode.name).put("skill", GameState.skill))
  }

  // ---- scenes ---------------------------------------------------------------------------------

  /**
   * Scene lighting. Spatial SDK has one sun, an ambient term and image-based lighting, and no real-time shadows, so
   * the scenery carries its own baked light (ambient occlusion and lamp pools in its textures, sun shadows in the
   * terrain texture). The live sun here must point the same way as the bake (modeling/build_terrain_tex.py).
   */
  private fun lighting(indoor: Boolean) {
    if (indoor) {
      // inside: soft top light and low ambient so the baked lamp pools and occlusion read
      getScene().setLightingEnvironment(
          ambientColor = Vector3(0.30f, 0.31f, 0.34f),
          sunColor = Vector3(2.4f, 2.3f, 2.15f),
          sunDirection = -Vector3(0.15f, 1.0f, 0.25f),
          environmentIntensity = 0.45f,
      )
    } else {
      // desert afternoon: hard warm sun from the same direction the terrain shadows were baked with, cool sky fill
      val d = DesertMap.def(GameState.map)
      getScene().setLightingEnvironment(
          ambientColor = d.ambient,
          sunColor = d.sunColor,
          sunDirection = -d.sunDir,
          environmentIntensity = d.envIntensity,
      )
    }
  }

  /** Builds the hangar (if needed), puts the player at the terminal and parks their mech on the garage pad. */
  private fun endCombat() {
    bots.clear()
    Combat.shots.clear()
    Vfx.clear()
    remotes.clear()
    CombatWorld.clear()
    respawnTimer = -1f
    HudState.respawn = 0
    HudState.banner = ""
    hud?.destroy(); hud = null
    if (windLoop != 0) { Sfx.stop(windLoop); windLoop = 0 }
    if (reactorLoop != 0) { Sfx.stop(reactorLoop); reactorLoop = 0 }
    GameState.scores = emptyMap()
    GameState.feed = emptyList()
    pickups.clear()
    beacons.values.forEach { it.destroy() }; beacons.clear()
    Teams.assign = emptyMap()
    HudState.blips = emptyList(); HudState.ammo = emptyList(); HudState.zone = ""; HudState.edge = false; HudState.sprint = ""
    GameState.teamScore = emptyMap()
    GameState.resultTitle = ""
    GameState.resultLines = emptyList()
    GameState.lives = emptyMap()
    GameState.wave = 0
    GameState.clock = 0
    waveActive = false
    overTimer = -1f
    clockAcc = 0f
    streak = 0; seenKills = 0
    outOfLives = false
    HudState.callout = ""
    HudState.lock = 0
  }

  private fun enterLobby() {
    endCombat()
    desert?.entities?.forEach { it.destroy() }
    desert = null
    DesertMap.unload()
    BayState.matchMode = false
    bay.clearMech()
    if (lobby == null) lobby = LobbyScene().also { it.build() }

    rig.limitBox = LobbyLayout.WALK_BOX
    rig.x = LobbyLayout.START.x
    rig.y = 0f
    rig.z = LobbyLayout.START.z
    rig.yawDegrees = LobbyLayout.START_YAW
    rig.locked = false
    rig.apply(getScene())
    lighting(indoor = true)
    bay.placeMech(LobbyLayout.MECH_PAD, 180f, LobbyLayout.BENCH, LobbyLayout.START)
    if (GameState.stage != Stage.MENU) GameState.stage = Stage.LOBBY
    if (!GameState.connected) soloRoster() else broadcastIfHost()
  }

  private fun broadcastIfHost() { if (net.isHost) broadcastLobby() }

  /** Team Battle: alternate pilots Red/Blue, then fill with bots so the sides are even. Other modes: no table. */
  private fun planTeams(pilots: List<Int>): Map<Int, Int> {
    if (GameState.mode != Mode.TEAM) return emptyMap()
    val t = LinkedHashMap<Int, Int>()
    pilots.sorted().forEachIndexed { i, id -> t[id] = if (i % 2 == 0) TeamIds.RED else TeamIds.BLUE }
    val n = GameState.botCount.coerceIn(0, GameState.MAX_BOTS)
    for (k in 1..n) {
      val red = t.values.count { it == TeamIds.RED }; val blue = t.values.count { it == TeamIds.BLUE }
      t[-k] = if (red <= blue) TeamIds.RED else TeamIds.BLUE
    }
    return t
  }

  /** Which pad each pilot starts on: inner ring for Survival, the far ring for PvP, own side in Team Battle. */
  private fun planSpawns(pilots: List<Int>, teams: Map<Int, Int>): Map<Int, Int> {
    val pads = DesertMap.readSpawns(context, GameState.map)
    val out = LinkedHashMap<Int, Int>()
    val taken = HashSet<Int>()
    for (id in pilots) {
      val ok = pads.indices.filter { i -> padAllowed(pads[i], teams[id]) && i !in taken }.ifEmpty { pads.indices.filter { it !in taken } }.ifEmpty { pads.indices.toList() }
      // on the big map: start about 150 m from the others (close enough to find a fight), teammates together
      val mine = teams[id]
      val foes = out.filter { (o, _) -> mine == null || teams[o] != mine }.map { pads[it.value].pos }
      val friends = out.filter { (o, _) -> mine != null && teams[o] == mine }.map { pads[it.value].pos }
      val pick = if (out.isEmpty()) ok[kotlin.random.Random.nextInt(ok.size)] else ok[Arena.choosePad(ok.map { pads[it].pos }, foes, friends, ideal = 170f, minFoe = 90f)]
      taken += pick; out[id] = pick
    }
    return out
  }

  private fun padAllowed(p: SpawnPoint, team: Int?): Boolean = when {
    GameState.mode == Mode.SURVIVAL -> !p.far
    team == TeamIds.RED -> p.far && p.pos.x < 0f
    team == TeamIds.BLUE -> p.far && p.pos.x >= 0f
    else -> p.far
  }

  private fun startMatch(spawns: Map<Int, Int>, bundles: Map<Int, JSONObject?>, mySpawnIndexIn: Int, teams: Map<Int, Int> = emptyMap()) {
    Teams.coop = GameState.mode == Mode.SURVIVAL
    Teams.assign = teams
    GameState.teamScore = emptyMap()
    GameState.hillOwner = 0
    val mySpawnIndex = if (mySpawnIndexIn >= 0) mySpawnIndexIn else spawns[GameState.myId] ?: 0
    lobby?.destroy()
    lobby = null
    endCombat()
    desert?.entities?.forEach { it.destroy() } // a second "start" must not stack another map on top of the first
    desert = null
    bay.clearMech()
    val loaded = DesertMap.load(context, GameState.map)
    spawnList = loaded.spawns
    desert = loaded
    pickups.load(loaded.pickups)
    GameState.stage = Stage.MATCH
    GameState.menuOpen = false
    BayState.matchMode = true
    lighting(indoor = false)

    fun spawn(i: Int) = loaded.spawns[Math.floorMod(i, loaded.spawns.size)]
    val mine = spawn(mySpawnIndex)
    // your mech waits on the pad facing the middle of the map; you stand a few metres in front of it
    bay.placeMech(mine.pos, mine.headingDeg)
    val rad = Math.toRadians(mine.headingDeg.toDouble())
    val dx = Math.sin(rad).toFloat()
    val dz = Math.cos(rad).toFloat()
    rig.limitBox = null
    rig.limitRadius = Arena.radius + 6f
    rig.x = mine.pos.x + dx * 6f
    rig.z = mine.pos.z + dz * 6f
    rig.y = DesertMap.groundY(rig.x, rig.z)
    rig.yawDegrees = mine.headingDeg + 180f // looking back at the mech
    rig.locked = false
    rig.apply(getScene())

    // everyone else
    for ((id, idx) in spawns) {
      if (id == GameState.myId) continue
      val bp = bundles[id]?.let { BlueprintBundle.fromJson(it) } ?: MechBlueprint()
      remotes.add(id, bp, spawn(idx))
    }

    // damage, shots and kills
    bay.armBody(GameState.myId)
    bay.brain.onShot = { spec, o, d, h -> announceShot(GameState.myId, spec, o, d, h) }
    bay.onPlayerDestroyed = { by -> onLocalDeath(by) }
    bots.onShot = { id, spec, o, d, h -> announceShot(id, spec, o, d, h) }
    bots.onKilled = { bot, by -> registerKill(bot.id, by) }
    bots.findRepair = { p -> pickups.nearest("repair", p) }
    bots.pads = loaded.spawns.map { it.pos to it.headingDeg }
    bots.padsFor = { team -> loaded.spawns.filter { padAllowed(it, Teams.assign.entries.firstOrNull { e -> e.value == team && e.key < 0 }?.value) }.map { it.pos to it.headingDeg } }
    bots.objective = if (GameState.mode == Mode.KOTH) ({ HILL }) else null
    bay.onFlaresUsed = { at, fwd -> sendFlares(GameState.myId, at, fwd) }
    GameState.lives = (spawns.keys.ifEmpty { setOf(GameState.myId) }).associateWith { GameState.SURVIVAL_LIVES }
    val table = LinkedHashMap<Int, Score>()
    if (simAuthority) {
      GameState.players.forEach { table[it.id] = Score(it.name, 0, 0) }
      if (table.isEmpty()) table[GameState.myId] = Score(GameState.name, 0, 0)
      val used = spawns.values.toSet()
      val skill = BotSkill.values()[GameState.skill.coerceIn(0, 2)]
      if (GameState.mode.pvp) {
        val n = GameState.botCount.coerceIn(0, GameState.MAX_BOTS)
        // each bot gets a free pad its team may use, spread out
        val spots = (1..n).map { k ->
          val ok = loaded.spawns.indices.filter { it !in used && padAllowed(loaded.spawns[it], teams[-k]) }.ifEmpty { loaded.spawns.indices.toList() }
          val pad = loaded.spawns[ok[(k * 5) % ok.size]]
          pad.pos to pad.headingDeg
        }
        bots.spawn(n, spots, skill)
        bots.bots.forEach { b -> table[b.id] = Score("Bot " + b.preset.name, 0, 0, true) }
        GameState.clock = if (GameState.mode == Mode.KOTH) 10 * 60 else GameState.MATCH_TIME
        if (GameState.mode == Mode.TEAM) GameState.teamScore = mapOf(TeamIds.RED to 0, TeamIds.BLUE to 0)
      } else {
        GameState.wave = 0
        GameState.clock = 8 // seconds to climb in before the first wave
      }
      GameState.scores = table
      if (GameState.connected) broadcastScores(null)
    }
    callout(when (GameState.mode) {
      Mode.SURVIVAL -> "SURVIVAL  ·  get in your mech"
      Mode.TEAM -> "TEAM BATTLE  ·  you are ${if (teamOfPlayer(GameState.myId) == TeamIds.RED) "RED" else "BLUE"}"
      Mode.KOTH -> "KING OF THE HILL  ·  hold the outpost pad"
      Mode.DEATHMATCH -> "DEATHMATCH  ·  first to ${GameState.killLimit}"
    }, 4f)
    Sfx.play("match_start", null, 1f)
    GameState.status = "Match started. Press Y next to your mech to climb in."
  }

  fun shutdown() {
    net.shutdown()
  }
}
