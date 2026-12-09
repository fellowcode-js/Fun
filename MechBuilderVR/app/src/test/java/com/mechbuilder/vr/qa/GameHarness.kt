package com.mechbuilder.vr.qa

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import com.mechbuilder.vr.Body
import com.mechbuilder.vr.PlayerRig
import com.mechbuilder.vr.game.GameState
import com.mechbuilder.vr.game.GameSystem
import com.mechbuilder.vr.combat.CombatWorld
import com.mechbuilder.vr.combat.MechBody
import com.mechbuilder.vr.combat.teamOfPlayer
import com.mechbuilder.vr.mech.BayState
import com.mechbuilder.vr.mech.MechAssembler
import com.mechbuilder.vr.mech.MechBaySystem
import com.mechbuilder.vr.mech.MechBrain
import com.mechbuilder.vr.mech.Shooter
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.SystemManager
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.Scene
import com.meta.spatial.toolkit.AvatarBody
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.createPanelEntity
import io.mockk.every
import io.mockk.mockk
import io.mockk.mockkObject
import io.mockk.mockkStatic
import io.mockk.spyk
import io.mockk.unmockkAll

/** Runs the real [GameSystem] (menus, lobby, match rules, bots, payouts) on the JVM on a fixed clock. */
class GameHarness {
  val ctx: Context = ApplicationProvider.getApplicationContext()
  val rig = PlayerRig()
  val bay: MechBaySystem = mockk(relaxed = true)
  val scene: Scene = mockk(relaxed = true)
  val avatar: AvatarBody = mockk(relaxed = true)
  val game: GameSystem
  var head = Pose(Vector3(0f, 1.6f, 0f))
  var time = 0f
  private var ticks = 0

  // ---- the player's mech, standing in for MechBaySystem ----
  val brain = MechBrain()
  var playerBody: MechBody? = null
  var mechPose: Pose? = null
  var wrecked = false
  var onPlayerDestroyed: ((Int) -> Unit)? = null
  var seated = true
  private val asm: MechAssembler
  fun poseAt(p: Vector3, yawDeg: Float) = Pose(p, Quaternion(0f, yawDeg, 0f))

  init {
    FakeEcs.install()
    mockkObject(Body)
    every { Body.avatar() } returns avatar
    every { Body.read(any(), any()) } returns null
    mockkStatic("com.meta.spatial.toolkit.EntityExtensionsKt")
    every { Entity.createPanelEntity(any<Int>(), any<Transform>(), *anyVararg()) } answers { mockk<Entity>(relaxed = true) }
    every { scene.getViewerPose() } answers { head }
    val sos = mockk<com.meta.spatial.toolkit.SceneObjectSystem>(relaxed = true)
    FakeEcs.track(sos); FakeEcs.track(bay); FakeEcs.track(scene); FakeEcs.track(avatar)
    asm = MechAssembler { sos }
    every { bay.brain } returns brain
    every { bay.body } answers { playerBody }
    every { bay.mechPoseNow() } answers { mechPose }
    every { bay.seated } answers { seated }
    every { bay.isWrecked } answers { wrecked }
    every { bay.onPlayerDestroyed = any() } answers { onPlayerDestroyed = firstArg() }
    every { bay.placeMech(any(), any(), any(), any()) } answers { mechPose = poseAt(firstArg(), secondArg()); playerBody?.pose = mechPose!! }
    every { bay.clearMech() } answers { mechPose = null }
    every { bay.armBody(any()) } answers {
      val id = firstArg<Int>()
      playerBody?.let { CombatWorld.remove(it) }
      wrecked = false
      val b = MechBody(id, teamOfPlayer(id), BayState.blueprint)
      b.pose = mechPose ?: Pose(Vector3(0f, 0f, 0f))
      b.onDestroyed = { by -> wrecked = true; CombatWorld.remove(b); onPlayerDestroyed?.invoke(by) }
      playerBody = b; brain.body = b; brain.shooter = Shooter(id, teamOfPlayer(id)); CombatWorld.localId = id; CombatWorld.add(b)
      brain.restart(BayState.blueprint)
      asm.build(BayState.blueprint, b.pose)
    }
    every { bay.respawn(any(), any()) } answers {
      val b = playerBody
      if (b != null) {
        b.reset(BayState.blueprint); b.authoritative = true; wrecked = false
        mechPose = poseAt(firstArg(), secondArg()); b.pose = mechPose!!; b.protectedFor = 3f
        CombatWorld.add(b); brain.refillAmmo(); asm.destroy(); asm.build(BayState.blueprint, b.pose)
      }
    }
    val real = GameSystem(ctx, rig, bay)
    game = spyk(real, recordPrivateCalls = false)
    FakeEcs.track(game)
    every { game.getScene() } returns scene
    val sm = mockk<SystemManager>(relaxed = true)
    FakeEcs.track(sm)
    val systems = HashMap<kotlin.reflect.KClass<*>, Any>()
    every { sm.findSystem(any<kotlin.reflect.KClass<com.meta.spatial.core.SystemBase>>()) } answers {
      @Suppress("UNCHECKED_CAST") val k = firstArg<kotlin.reflect.KClass<com.meta.spatial.core.SystemBase>>()
      systems.getOrPut(k) { io.mockk.mockkClass(k, relaxed = true).also { FakeEcs.track(it) } } as com.meta.spatial.core.SystemBase
    }
    every { game.systemManager } returns sm
    real.systemManager = sm
    game.systemManager = sm
  }

  fun step(dt: Float = 1f / 30f) {
    time += dt
    if (++ticks % 4 == 0) FakeEcs.forget()
    game.frame(dt, avatar)
    mechPose?.let { p -> playerBody?.pose = p; brain.update(dt, asm, p) }
  }
  fun run(seconds: Float, dt: Float = 1f / 30f, each: (() -> Unit)? = null) {
    var t = 0f
    while (t < seconds) { step(dt); each?.invoke(); t += dt }
  }

  fun close() { runCatching { game.shutdown() }; FakeEcs.uninstall(); unmockkAll() }
  companion object { fun resetGlobals() { GameState.menuOpen = true } }
}
