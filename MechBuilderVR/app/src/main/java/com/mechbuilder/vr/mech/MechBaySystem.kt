package com.mechbuilder.vr.mech

import android.content.Context
import com.mechbuilder.vr.Body
import com.mechbuilder.vr.HandReading
import com.mechbuilder.vr.PlayerRig
import com.mechbuilder.vr.Pointer
import com.mechbuilder.vr.Settings
import com.mechbuilder.vr.Comfort
import com.mechbuilder.vr.RigMotion
import com.mechbuilder.vr.Sticks
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.Obstacles
import com.mechbuilder.vr.combat.Target
import com.mechbuilder.vr.combat.feet
import com.mechbuilder.vr.game.HudState
import com.mechbuilder.vr.combat.Zone
import com.mechbuilder.vr.combat.teamOfPlayer
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.fx.Vfx
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.R
import com.mechbuilder.vr.VrConfig
import com.mechbuilder.vr.horizontalLength
import com.mechbuilder.vr.yawFacing
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import androidx.core.net.toUri
import com.meta.spatial.core.Color4
import com.meta.spatial.toolkit.AvatarSystem
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Sphere
import com.meta.spatial.toolkit.TransformParent
import com.meta.spatial.toolkit.Grabbable
import com.meta.spatial.toolkit.GrabbableType
import com.meta.spatial.toolkit.SceneObjectSystem
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.Visible
import com.meta.spatial.toolkit.createPanelEntity
import com.meta.spatial.runtime.ButtonBits
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Owns the mech on the pad, the bay panel and the cockpit.
 *
 *  - Left Y toggles the bay. The first time, the mech appears [VrConfig.MECH_SPAWN_DISTANCE] metres ahead.
 *  - Any change in [BayState] rebuilds or repaints the mech.
 *  - "Enter cockpit" moves the player's view into the seat and locks walking. Y leaves again.
 */
class MechBaySystem(
    private val context: Context,
    private val rig: PlayerRig,
    private val applyRig: () -> Unit,
) : SystemBase() {
  private val assembler = MechAssembler { systemManager.findSystem<SceneObjectSystem>() }.also { it.withCockpit = true }
  val brain = MechBrain()
  private val cockpit = CockpitControls(brain)
  private val seatFx = SeatTransition(rig)
  private var seenLogic = -1
  private var seenControls = -1
  private var lastNs = 0L
  private val spawner = ShapeSpawner { systemManager.findSystem<SceneObjectSystem>() }
  private var panel: Entity? = null
  private var benchPose: Pose? = null
  private var benchRoot: Entity? = null
  private val benchChildren = mutableListOf<Entity>()
  private var seenWorkshop = -1
  private var mechPose: Pose? = null
  private var seenGeometry = -1
  private var seenPaint = -1
  private var inCockpit = false
  private var savedRig = Triple(0f, 0f, 0f)
  private var savedYaw = 0f

  // ---- match state: damage model, driving ---------------------------------------------------------
  /** The local pilot's damage model. Created by [armBody] when a match starts. */
  var body: MechBody? = null
    private set
  /** Called when the player's mech is destroyed, with the id of whoever did it. */
  var onPlayerDestroyed: ((Int) -> Unit)? = null
  private var wrecked = false
  private var velX = 0f
  private var velZ = 0f
  private var velY = 0f
  private var air = 0f // height above the ground while jumping
  private var jumpCooldown = 0f
  private var stridePhase = 0f
  private var sinceStep = 0f
  private var driveMoved = false
  private var lastDt = 0f
  private var seenForge = -1
  private var seenPage: BayState.Page? = null
  private var dashCd = 0f
  private var dashT = 0f
  private var flareCd = 0f
  private var stickX = 0f
  private var stickY = 0f
  private val lastInput = HashMap<String, Double>()
  /** Set by GameSystem so flares reach the other players. */
  var onFlaresUsed: ((Vector3, Vector3) -> Unit)? = null
  private var snapLatched = false
  companion object { const val LOCK_TIME = 0.7f }

  override fun execute() {
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceAtMost(0.1f)
    lastNs = now
    lastDt = dt
    seatFx.update(dt, getScene(), systemManager.findSystem<SceneObjectSystem>(), mechYawDeg, applyRig)

    val body = Body.avatar() ?: return
    val left = Body.read(body, left = true)
    val right = Body.read(body, left = false)
    if (left != null && left.justPressed(VrConfig.BAY_BUTTON)) togglePanel()
    if (BayState.wantsPanel) {
      BayState.wantsPanel = false
      if (panel == null) togglePanel()
    }

    if (panel != null && benchPose != null && (seenWorkshop != Workshop.version || seenForge != Forge.version || seenPage != BayState.page)) {
      seenWorkshop = Workshop.version
      seenForge = Forge.version
      seenPage = BayState.page
      rebuildBench()
    }

    val poseBeforeDrive = mechPose
    if (inCockpit && BayState.matchMode && !wrecked && panel == null && !seatFx.dark) drive(dt, left, right)
    // seated, the play space rides with the mech: carry this frame's hand readings along with it
    val after = mechPose
    if (inCockpit && poseBeforeDrive != null && after != null && after !== poseBeforeDrive) RigMotion.moved(after * poseBeforeDrive.inverse())
    if (inCockpit && !wrecked) controllerInputs(left, right)
    dashCd = max(0f, dashCd - dt); flareCd = max(0f, flareCd - dt); dashT = max(0f, dashT - dt)
    brain.dashReady = dashCd <= 0f; brain.flaresReady = flareCd <= 0f
    updateAim()
    jumpCooldown = max(0f, jumpCooldown - dt)

    val pose = mechPose
    if (pose != null && !wrecked) {
      var restart = false
      var rebuildControls = false
      if (seenGeometry != BayState.geometryVersion) {
        seenGeometry = BayState.geometryVersion
        seenPaint = BayState.paintVersion
        assembler.build(BayState.blueprint, pose)
        restart = true
        rebuildControls = true
      } else if (seenPaint != BayState.paintVersion) {
        seenPaint = BayState.paintVersion
        assembler.repaint(BayState.blueprint.paint)
      }
      if (seenLogic != BayState.logicVersion) {
        seenLogic = BayState.logicVersion
        restart = true
      }
      if (seenControls != BayState.controlsVersion) {
        seenControls = BayState.controlsVersion
        rebuildControls = true
        restart = true // control ids may have changed
      }
      if (restart) brain.restart(BayState.blueprint)
      if (rebuildControls) cockpit.rebuild(BayState.blueprint, pose, assembler.seatLocal, show = inCockpit)
      brain.update(dt, assembler, pose)
      // read the hands again: the drive above may have moved the cockpit this frame
      cockpit.update(Body.read(body, left = true), Body.read(body, left = false), pose, assembler.seatLocal, BayState.moveControls && panel == null)
    }

    if (BayState.wantsCockpit) {
      BayState.wantsCockpit = false
      if (StatCalc.compute(BayState.blueprint).deployable && com.mechbuilder.vr.career.Profile.deployable(BayState.blueprint)) enterCockpit()
    }
    if (BayState.wantsExit) {
      BayState.wantsExit = false
      if (inCockpit) leaveCockpit()
    }
    if (BayState.wantsSave >= 0) {
      val i = BayState.wantsSave; BayState.wantsSave = -1
      BlueprintStore.save(context, BayState.blueprint.copy(name = "Mech ${i + 1}"))
      BayState.savedNames = BlueprintStore.list(context)
      BayState.toast = "Saved Mech ${i + 1}."
    }
    if (BayState.wantsLoad >= 0) {
      val i = BayState.wantsLoad; BayState.wantsLoad = -1
      val bp = BlueprintStore.load(context, "Mech ${i + 1}")
      if (bp != null) { BayState.replace(bp); BayState.toast = "Loaded Mech ${i + 1}." } else BayState.toast = "Nothing in that slot."
    }
  }

  // ---- panel + mech placement -------------------------------------------------------------------

  private fun headFlat(): Triple<Vector3, Float, Float> {
    val head = getScene().getViewerPose()
    val look = head.q * Vector3.Forward
    val len = look.horizontalLength()
    val fx = if (len > 0.05f) look.x / len else 0f
    val fz = if (len > 0.05f) look.z / len else 1f
    return Triple(head.t, fx, fz)
  }

  private fun togglePanel() {
    if (BayState.matchMode && !inCockpit && panel == null) {
      // in a match the bay is only reachable from the pilot seat: Y next to your mech climbs in
      val mp = mechPose ?: return
      if (wrecked) return
      val head = getScene().getViewerPose().t
      val dx = head.x - mp.t.x
      val dz = head.z - mp.t.z
      if (dx * dx + dz * dz < 9f * 9f && StatCalc.compute(BayState.blueprint).deployable && com.mechbuilder.vr.career.Profile.deployable(BayState.blueprint)) enterCockpit()
      return
    }
    val existing = panel
    if (existing != null) {
      existing.destroy()
      panel = null
      clearBench() // your unsaved draft stays; the bench redraws it next time
      Pointer.bay = false
      return
    }
    val (headPos, fx, fz) = headFlat()
    if (mechPose == null) {
      // stand the mech ahead of the player, front toward them
      val p = Vector3(headPos.x + fx * VrConfig.MECH_SPAWN_DISTANCE, 0f, headPos.z + fz * VrConfig.MECH_SPAWN_DISTANCE)
      mechPose = Pose(p, yawFacing(-fx, -fz))
      mechYawDeg = Math.toDegrees(atan2((-fx).toDouble(), (-fz).toDouble())).toFloat()
      BayState.savedNames = BlueprintStore.list(context)
      seenGeometry = -1
      BayState.geometryVersion++
      // the workbench sits ahead and to the right, turned to face the player
      val rx = fz; val rz = -fx
      benchPose = Pose(Vector3(headPos.x + fx * 4.5f + rx * 2.4f, 0f, headPos.z + fz * 4.5f + rz * 2.4f), yawFacing(-fx, -fz))
      Workshop.refresh(context)
      Forge.refresh(context)
      seenWorkshop = -1
    }
    val pos = Vector3(headPos.x + fx * 1.4f, headPos.y - 0.1f, headPos.z + fz * 1.4f)
    panel = Entity.createPanelEntity(
        R.id.mech_bay_panel,
        Transform(Pose(pos, Quaternion.lookRotationAroundY(pos - headPos))),
        Grabbable(type = GrabbableType.PIVOT_Y),
    )
    // the default laser pointers are what click the panel, so show the controllers while it is open
    Pointer.bay = true
  }

  private var mechYawDeg = 0f

  // ---- workbench: draws the part being built, its mount points and the selected-shape marker -------

  private fun marker(root: Entity, pos: Vector3, radius: Float, color: Color4): Entity =
      Entity.create(
          listOf(
              Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
              Sphere(1f),
              Scale(Vector3(radius, radius, radius)),
              Material().apply { baseColor = color; unlit = true },
              Transform(Pose(pos)),
              TransformParent(root),
          ),
      )

  private fun clearBench() {
    benchChildren.forEach { it.destroy() }
    benchChildren.clear()
    benchRoot?.destroy()
    benchRoot = null
    seenWorkshop = -1
  }

  private fun rebuildBench() {
    clearBench()
    seenWorkshop = Workshop.version
    val fd = Forge.draft
    if (BayState.page == BayState.Page.FORGE && fd != null) {
      // the Weapon Malyu shows the gun it is building, lying across the bench at full size
      val pose = benchPose ?: return
      val root = Entity.create(listOf(Transform(pose)))
      benchRoot = root
      val sign = VrConfig.GLTF_Z_SIGN
      for ((model, off) in Forge.layout(fd)) {
        val e = Entity.create(
            listOf(
                Mesh("apk:///$model".toUri(), hittable = MeshCollision.NoCollision),
                Transform(Pose(Vector3(off.x, off.y + 1.0f, off.z * sign + 1.0f), Quaternion(0f, 0f, 0f))),
                TransformParent(root),
            ),
        )
        benchChildren += e
      }
      benchChildren += marker(root, Vector3(0f, 1.0f + Forge.muzzle(fd).y, Forge.muzzle(fd).z * sign + 1.0f), 0.05f, Color4(1f, 0.45f, 0.05f, 1f))
      return
    }
    val d = Workshop.draft ?: return
    val pose = benchPose ?: return
    spawner.paint = BayState.blueprint.paint
    val root = Entity.create(listOf(Transform(pose)))
    benchRoot = root

    // shrink big parts so they fit the bench; editing numbers stay true size
    val (lo, hi) = CustomStats.bounds(d)
    val extent = maxOf(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 1.2f)
    val k = minOf(1f, 2.4f / extent)

    // pad
    benchChildren += Entity.create(
        listOf(
            Mesh("mesh://sphere".toUri(), hittable = MeshCollision.NoCollision),
            Sphere(1f),
            Scale(Vector3(1.4f, 0.03f, 1.4f)),
            Material().apply { baseColor = Color4(0.08f, 0.09f, 0.11f, 1f) },
            Transform(Pose(Vector3(0f, -0.03f, 0f))),
            TransformParent(root),
        ),
    )
    val cyan = Color4(0.1f, 0.85f, 1f, 1f)
    val orange = Color4(1f, 0.45f, 0.05f, 1f)
    // mount points
    val def = PartCatalog.fromCustom(d)
    val sign = VrConfig.GLTF_Z_SIGN
    if (def.sockets.isEmpty() || d.category == "arm") benchChildren += marker(root, Vector3(0f, 0f, 0f), 0.05f * k + 0.02f, cyan)
    def.sockets.values.forEach { s -> benchChildren += marker(root, Vector3(s.pos.x * k, s.pos.y * k, s.pos.z * sign * k), 0.035f, cyan) }
    // the shapes
    d.shapes.forEach { benchChildren += spawner.spawn(root, it, Vector3(0f, 0f, 0f), false, PartScale(), k) }
    // selected marker
    d.shapes.getOrNull(Workshop.selected)?.let { s ->
      benchChildren += marker(root, Vector3(s.pos.x * k, s.pos.y * k, s.pos.z * k), 0.045f, orange)
    }
  }

  // ---- driving and damage -------------------------------------------------------------------------

  /** Starts tracking damage for the local mech. Call once the match mech has been placed. */
  fun armBody(id: Int) {
    disarmBody()
    wrecked = false
    val b = MechBody(id, teamOfPlayer(id), BayState.blueprint)
    b.pose = mechPose ?: Pose(Vector3(0f, 0f, 0f))
    b.onDamaged = { amount, _, point, _ ->
      Sfx.play("take_damage", null, min(1f, 0.45f + amount / 70f))
      sinceHit = 0f
      // which side the hit came from, relative to where the mech faces: 0 front, 1 right, 2 back, 3 left
      val p = mechPose
      if (p != null) {
        val f = p.q * Vector3.Forward
        val dx = point.x - p.t.x; val dz = point.z - p.t.z
        val fwd = dx * f.x + dz * f.z
        val right = dx * f.z - dz * f.x
        HudState.hitSide = if (kotlin.math.abs(fwd) >= kotlin.math.abs(right)) (if (fwd >= 0f) 0 else 2) else (if (right >= 0f) 1 else 3)
        HudState.hitFlash = 1f
        if (inCockpit && amount > 25f) hudPose()?.let { Vfx.sparks(it.add(Vector3(0f, 0.25f, 0f)), 5, 3f) }
      }
    }
    b.onZoneLost = { z ->
      Sfx.play("part_break", null, 1f)
      Vfx.explosion(b.zoneCentre(z), 0.7f)
      BayState.toast = "${z.label} destroyed!"
      BrainState.say("${z.label} lost")
    }
    b.onDestroyed = { by -> playerDestroyed(by) }
    body = b
    brain.body = b
    brain.shooter = Shooter(id, teamOfPlayer(id))
    CombatWorld.localId = id
    CombatWorld.add(b)
    brain.onDash = { dash() }
    brain.onFlares = { flares() }
  }

  fun disarmBody() {
    body?.let { CombatWorld.remove(it) }
    body = null
    brain.body = null
    wrecked = false
    velX = 0f; velZ = 0f; velY = 0f; air = 0f
  }

  private var sinceHit = 99f

  private fun playerDestroyed(by: Int) {
    val b = body ?: return
    val c = b.zoneCentre(Zone.TORSO)
    Vfx.explosion(c, 3f)
    Sfx.play("mech_death", c, 1f, reach = 160f)
    seatFx.cancel()
    if (inCockpit) leaveNow()
    wrecked = true
    assembler.destroy()
    mechPose?.let { cockpit.rebuild(BayState.blueprint, it, assembler.seatLocal, show = false) }
    CombatWorld.remove(b)
    BayState.toast = "Mech destroyed."
    onPlayerDestroyed?.invoke(by)
  }

  /** Brings the pilot back in a fresh mech on a spawn pad and straight into the seat. */
  fun respawn(pos: Vector3, headingDeg: Float) {
    val b = body ?: return
    seatFx.cancel()
    b.reset(BayState.blueprint)
    b.authoritative = true
    wrecked = false
    velX = 0f; velZ = 0f; velY = 0f; air = 0f
    placeMech(pos, headingDeg)
    b.pose = mechPose ?: b.pose
    b.protectedFor = 3f
    CombatWorld.add(b)
    brain.refillAmmo()
    dashCd = 0f; flareCd = 0f
    Sfx.play("respawn", null, 0.9f)
    enterCockpit()
  }

  val isWrecked get() = wrecked
  val seated get() = inCockpit
  val speedNow: Float get() = sqrt(velX * velX + velZ * velZ)
  /** Where the cockpit display hangs: in front of the seat, low, in world space. */
  fun hudPose(): Vector3? { val p = mechPose ?: return null; return p.t.add(p.q * assembler.seatLocal.add(Vector3(0f, -0.3f, 0.885f))) }

  /** Converges the pilot's gaze on whatever it hits, so every barrel fires at the point you are looking at. */
  private var lockCandidate: Target? = null
  private var lockTimer = 0f

  private fun updateAim() {
    if (!inCockpit || !BayState.matchMode) { brain.aimPoint = null; brain.lockTarget = null; HudState.lock = 0; return }
    val head = getScene().getViewerPose()
    val d = head.q * Vector3.Forward
    val sh = brain.shooter
    val wall = Obstacles.rayDist(head.t, d, 400f)
    val hit = CombatWorld.ray(head.t, d, wall, 0.3f, sh::skip)
    // missile lock: hold your gaze on an enemy for LOCK_TIME seconds; it holds while they stay roughly in view
    val dt = lastDt
    val seen = hit?.target ?: CombatWorld.ray(head.t, d, wall, 2.5f, sh::skip)?.target
    if (seen != null && seen === lockCandidate) lockTimer += dt else if (seen != null) { lockCandidate = seen; lockTimer = dt } else lockTimer = max(0f, lockTimer - dt * 0.5f)
    val cur = brain.lockTarget
    if (cur != null && (!cur.alive || !inView(head, cur))) { brain.lockTarget = null }
    if (brain.lockTarget == null && lockCandidate != null && lockTimer >= LOCK_TIME) {
      brain.lockTarget = lockCandidate
      Sfx.play("button", null, 0.9f, pitch = 1.6f)
    }
    HudState.lock = when { brain.lockTarget != null -> 2; lockTimer > 0.05f -> 1; else -> 0 }
    brain.aimPoint = when {
      hit != null -> hit.point
      d.y < -0.02f -> {
        val t = ((head.t.y - Ground.y(head.t.x, head.t.z)) / -d.y).coerceIn(5f, 300f)
        head.t.add(d.mulf(t))
      }
      wall < 400f -> head.t.add(d.mulf(wall))
      else -> head.t.add(d.mulf(200f))
    }
  }

  /** True while [t] is within ~35 degrees of where the pilot is looking and not behind cover. */
  private fun inView(head: Pose, t: Target): Boolean {
    val c = (t as? MechBody)?.aimPoint ?: t.spheres().firstOrNull()?.c ?: return false
    val to = c.sub(head.t)
    val l = kotlin.math.sqrt(to.x * to.x + to.y * to.y + to.z * to.z)
    if (l < 1f) return true
    val f = head.q * Vector3.Forward
    return (to.x * f.x + to.y * f.y + to.z * f.z) / l > 0.82f && Obstacles.lineOfSight(head.t, c)
  }

  /** Left stick moves the mech, right stick turns it, right B jumps if the mech has jump jets. */
  private fun drive(dt: Float, left: HandReading?, right: HandReading?) {
    val b = body ?: return
    val old = mechPose ?: return
    if (!b.alive) return
    val sf = b.speedFactor
    val (sx, sy) = Sticks.move(left)
    stickX = sx; stickY = sy
    val turn = Sticks.turn(right)
    val heavy = (b.stats.mass / 60f).coerceIn(0f, 1f)
    if (Settings.mechSmoothTurn) {
      mechYawDeg += turn * VrConfig.TURN_SIGN * (75f - 25f * heavy) * sf * dt
    } else if (turn != 0f && !snapLatched) {
      snapLatched = true
      mechYawDeg += turn * VrConfig.TURN_SIGN * Settings.snapTurnDeg
    }
    if (turn == 0f) snapLatched = false

    val rad = Math.toRadians(mechYawDeg.toDouble())
    val fx = sin(rad).toFloat(); val fz = cos(rad).toFloat()
    val rx = fz; val rz = -fx
    // Overdrive: hold the right stick in to run 60 % faster while pushing forward; it builds heat and stops when hot
    val wantSprint = BayState.matchMode && right?.isDown(ButtonBits.ButtonThumbRClick) == true && sy > 0.3f && !cockpit.handBusy(false)
    sprinting = wantSprint && brain.heatFraction < 0.9f && !b.lost(Zone.LEGS)
    if (sprinting) brain.addHeat(b.stats.heatCapacity * 0.09f * dt)
    val top = b.stats.topSpeed / VrConfig.MECH_SPEED_DIVISOR * sf * (if (sprinting) 1.6f else 1f)
    val tx = (rx * sx + fx * sy) * top
    val tz = (rz * sx + fz * sy) * top
    val k = if (dashT > 0f) 0f else min(1f, (5f - 2.5f * heavy) * dt)
    velX += (tx - velX) * k
    velZ += (tz - velZ) * k
    if (dashT > 0f && Math.random() < 0.6) Vfx.thruster(thrusterPoint(old), 1.2f)

    var x = old.t.x + velX * dt
    var z = old.t.z + velZ * dt
    // bump other mechs instead of walking through them
    for (o in CombatWorld.all()) {
      if (o === b || !o.alive) continue
      val c = o.feet()
      val dx = x - c.x; val dz = z - c.z
      val dd = sqrt(dx * dx + dz * dz)
      if (dd < 3.6f && dd > 0.01f) { x += dx / dd * (3.6f - dd); z += dz / dd * (3.6f - dd) }
    }
    val r = sqrt(x * x + z * z)
    if (r > rig.limitRadius - 6f) { val f = (rig.limitRadius - 6f) / r; x *= f; z *= f }
    // cover is solid; jump jets can carry you onto low props
    Obstacles.push(x, z, 2.0f, Ground.y(x, z) + air).let { (px, pz) ->
      if (px != x || pz != z) { velX *= 0.6f; velZ *= 0.6f }
      x = px; z = pz
    }

    // jump jets
    if (b.stats.canJump && !b.lost(Zone.BACK) && right != null && right.justPressed(ButtonBits.ButtonB) && air <= 0.01f && jumpCooldown <= 0f) {
      velY = 10f; jumpCooldown = 1.6f
      Sfx.play("jump", old.t, 1f)
    }
    val wasAir = air > 0.01f
    if (air > 0.01f || velY > 0f) {
      velY -= 18f * dt
      air = max(0f, air + velY * dt)
      if (air <= 0f) { velY = 0f; if (wasAir) { Sfx.play("land", old.t, 1f); Vfx.dust(Vector3(x, Ground.y(x, z), z), 1.4f) } }
      else { Vfx.thruster(thrusterPoint(old), 1f) }
    }
    val gy = Ground.y(x, z)
    val pose = Pose(Vector3(x, gy + air, z), yawFacing(fx, fz))
    mechPose = pose
    b.pose = pose
    assembler.setPose(pose)

    // seat and view follow the mech
    seatFx.rigFor(SeatTransition.eyePose(pose, assembler.seatLocal), mechYawDeg)
    applyRig()

    // footsteps, with a rumble you hear but do not see (no view bob in VR)
    val sp = sqrt(velX * velX + velZ * velZ)
    if (sp > 0.8f && air <= 0.01f) {
      stridePhase += sp * dt * 0.45f
      if (stridePhase >= 1f) { stridePhase -= 1f; Sfx.play("footstep", pose.t, 0.9f, reach = 70f); Vfx.dust(pose.t, 0.25f) }
    }
    driveMoved = sp > 0.1f
    Comfort.drive = (sp / 12f).coerceIn(0f, 1f) * 0.8f
    if (Settings.mechSmoothTurn) Comfort.turn = max(Comfort.turn, kotlin.math.abs(turn) * 0.7f) else if (turn != 0f && snapLatched) Comfort.turn = 1f
  }

  /**
   * Controller buttons, every frame while seated. They are always readable from scripts (trig_l, grip_r, btn_a ...).
   * If the script does not read any of them, these default bindings drive the weapons directly:
   * triggers fire the arm weapons, grips fire the shoulder weapons (right grip also the backpack),
   * A dashes, X drops flares, left stick click reloads. B (jump) is handled by [drive].
   */
  private fun controllerInputs(left: HandReading?, right: HandReading?) {
    fun down(h: HandReading?, bit: Int) = h?.isDown(bit) == true
    val v = linkedMapOf(
        "trig_l" to down(left, ButtonBits.ButtonTriggerL), "trig_r" to down(right, ButtonBits.ButtonTriggerR),
        "grip_l" to down(left, ButtonBits.ButtonSqueezeL), "grip_r" to down(right, ButtonBits.ButtonSqueezeR),
        "btn_a" to down(right, ButtonBits.ButtonA), "btn_b" to down(right, ButtonBits.ButtonB), "btn_x" to down(left, ButtonBits.ButtonX),
        "stick_l" to down(left, ButtonBits.ButtonThumbLClick), "stick_r" to down(right, ButtonBits.ButtonThumbRClick),
    )
    for ((k, on) in v) {
      val d = if (on) 1.0 else 0.0
      if (lastInput[k] != d) { lastInput[k] = d; brain.setInput(k, d) }
    }
    // the tactical map works whatever the script does
    if (BayState.matchMode && left?.justPressed(ButtonBits.ButtonMenu) == true) com.mechbuilder.vr.game.HudState.mapOpen = !com.mechbuilder.vr.game.HudState.mapOpen
    if (brain.scriptUsesController || !BayState.matchMode || panel != null || BayState.moveControls) return
    // grips double as "grab" for cockpit controls: only fire with them when the hand is not on a control
    if (v["trig_l"] == true && !cockpit.handBusy(true)) brain.trigger(0)
    if (v["trig_r"] == true && !cockpit.handBusy(false)) brain.trigger(1)
    if (v["grip_l"] == true && !cockpit.handBusy(true)) brain.trigger(2)
    if (v["grip_r"] == true && !cockpit.handBusy(false)) { brain.trigger(3); brain.trigger(4) }
    if (right?.justPressed(ButtonBits.ButtonA) == true) dash()
    if (left?.justPressed(ButtonBits.ButtonX) == true) flares()
    if (left?.justPressed(ButtonBits.ButtonThumbLClick) == true) brain.reloadAll()
  }

  /** A short thruster burst along the stick (or forward). 3 s cooldown, costs heat. */
  fun dash(): Boolean {
    val b = body ?: return false
    val p = mechPose ?: return false
    if (dashCd > 0f || !b.alive || !BayState.matchMode) return false
    dashCd = 3f; dashT = 0.35f
    val rad = Math.toRadians(mechYawDeg.toDouble())
    val fx = sin(rad).toFloat(); val fz = cos(rad).toFloat()
    var dx = fz * stickX + fx * stickY; var dz = -fx * stickX + fz * stickY
    val l = sqrt(dx * dx + dz * dz)
    if (l < 0.2f) { dx = fx; dz = fz } else { dx /= l; dz /= l }
    val power = if (b.lost(Zone.BACK)) 11f else 17f
    velX = dx * power; velZ = dz * power
    brain.addHeat(b.stats.heatCapacity * 0.12f)
    Sfx.play("jump", p.t, 1f, pitch = 1.3f)
    repeat(4) { Vfx.thruster(thrusterPoint(p), 1.4f) }
    Vfx.dust(p.t, 1.2f)
    return true
  }

  /** Decoy flares: missiles chasing you mostly go for them. 15 s cooldown. */
  fun flares(): Boolean {
    val b = body ?: return false
    val p = mechPose ?: return false
    if (flareCd > 0f || !b.alive || !BayState.matchMode) return false
    flareCd = 15f
    val at = p.t.add(Vector3(0f, assembler.height * 0.75f, 0f))
    val fwd = p.q * Vector3.Forward
    Combat.shots.flares(b.id, at, fwd)
    onFlaresUsed?.invoke(at, fwd)
    return true
  }

  val dashCooldown get() = dashCd
  /** True while Overdrive is pushing the mech. */
  var sprinting = false
    private set
  val flareCooldown get() = flareCd

  /** Where the jump-jet flame comes from: low on the back of the mech. */
  private fun thrusterPoint(p: Pose): Vector3 = p.t.add(p.q * Vector3(0f, assembler.height * 0.45f, -0.9f * VrConfig.GLTF_Z_SIGN))

  /** True while the mech is moving under the pilot's control, for the network layer. */
  val moving get() = driveMoved

  // ---- cockpit -----------------------------------------------------------------------------------

  /** Climb in: fade out, sit (head on the seat's eye point, facing forward), fade in. */
  private fun enterCockpit() {
    if (inCockpit || seatFx.busy || mechPose == null) return
    panel?.destroy(); panel = null
    Pointer.bay = false
    seatFx.start({ seatNow() }, { mechPose?.let { SeatTransition.eyePose(it, assembler.seatLocal) } })
  }

  /** Climb out with the same fade, back to where the player stood. */
  private fun leaveCockpit() {
    if (!inCockpit || seatFx.busy) return
    seatFx.start({ leaveNow() }, null)
  }

  private fun seatNow() {
    val pose = mechPose ?: return
    panel?.destroy(); panel = null
    clearBench()
    Pointer.bay = false
    savedRig = Triple(rig.x, rig.y, rig.z)
    savedYaw = rig.yawDegrees
    // first guess from the last calibration; SeatTransition then lines the real head up while it is dark
    seatFx.rigFor(SeatTransition.eyePose(pose, assembler.seatLocal), mechYawDeg)
    rig.locked = true
    applyRig()
    inCockpit = true
    assembler.cockpitVisible = true
    BayState.inCockpit = true
    BayState.page = BayState.Page.CONTROLS
    cockpit.rebuild(BayState.blueprint, pose, assembler.seatLocal, show = true)
    brain.restart(BayState.blueprint)
  }

  private fun leaveNow() {
    if (!inCockpit) return
    rig.x = savedRig.first; rig.y = savedRig.second; rig.z = savedRig.third
    rig.yawDegrees = savedYaw
    rig.locked = false
    applyRig()
    inCockpit = false
    assembler.cockpitVisible = false
    BayState.inCockpit = false
    BayState.moveControls = false
    panel?.destroy(); panel = null
    Pointer.bay = false
    mechPose?.let { cockpit.rebuild(BayState.blueprint, it, assembler.seatLocal, show = false) }
  }

  /** Puts the player's mech on a spot (used when a match starts) and rebuilds it. */
  fun placeMech(p: Vector3, yawDeg: Float, bench: Vector3? = null, benchFaces: Vector3? = null) {
    val rad = Math.toRadians(yawDeg.toDouble())
    mechPose = Pose(p, yawFacing(Math.sin(rad).toFloat(), Math.cos(rad).toFloat()))
    mechYawDeg = yawDeg
    if (bench != null) {
      val f = benchFaces ?: Vector3(0f, 0f, 0f)
      benchPose = Pose(bench, yawFacing(f.x - bench.x, f.z - bench.z))
      Workshop.refresh(context)
      Forge.refresh(context)
      seenWorkshop = -1
    } else {
      benchPose = null
    }
    BayState.savedNames = BlueprintStore.list(context)
    seenGeometry = -1
    BayState.geometryVersion++
  }

  /** Removes the mech and everything attached to it (leaving a match). */
  fun clearMech() {
    seatFx.cancel()
    if (inCockpit) leaveNow()
    disarmBody()
    cockpit.destroy()
    brain.stop()
    assembler.destroy()
    mechPose = null
    benchPose = null
    clearBench()
    seenGeometry = -1
  }

  /** The mech's current spot, for the networking layer. */
  fun mechPoseNow(): Pose? = mechPose
  val blueprintNow get() = BayState.blueprint
}
