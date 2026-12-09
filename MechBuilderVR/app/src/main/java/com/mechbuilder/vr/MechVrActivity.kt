package com.mechbuilder.vr

import android.os.Bundle
import android.view.MotionEvent
import androidx.core.net.toUri
import androidx.compose.ui.platform.ComposeView
import com.mechbuilder.vr.fx.Sfx
import com.mechbuilder.vr.game.GameSystem
import com.mechbuilder.vr.game.HudPanel
import com.mechbuilder.vr.game.MainMenuPanel
import com.mechbuilder.vr.game.RosterPanel
import com.mechbuilder.vr.game.TerminalPanel
import com.mechbuilder.vr.game.LobbyLayout
import com.mechbuilder.vr.mech.MechBayPanel
import com.mechbuilder.vr.mech.MechBaySystem
import com.mechbuilder.vr.mech.PartCatalog
import com.meta.spatial.compose.ComposeFeature
import com.meta.spatial.compose.ComposeViewPanelRegistration
import com.meta.spatial.toolkit.DpPerMeterDisplayOptions
import com.meta.spatial.toolkit.PanelRegistration
import com.meta.spatial.toolkit.PanelStyleOptions
import com.meta.spatial.toolkit.QuadShapeOptions
import com.meta.spatial.toolkit.UIPanelSettings
import com.meta.spatial.core.Color4
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.SpatialFeature
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.ReferenceSpace
import com.meta.spatial.toolkit.AppSystemActivity
import com.meta.spatial.toolkit.AvatarSystem
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.Sphere
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.vr.LocomotionSystem
import com.meta.spatial.vr.LocomotionControls
import com.meta.spatial.vr.VRFeature
import com.meta.spatial.vr.VrInputSystemType
import kotlin.math.cos
import kotlin.math.sin

/**
 * Entry point. VR + walking + snap turn + gloved hands + the left X tool wheel + the left Y mech bay
 * (customisable mech, paint, cockpit), standing in a plain test arena. Other game systems get registered in [onCreate] the same way these do.
 */
/** Panel layouts are drawn for 1000 dp per metre (the SDK default of 500 cut them off). */
const val UI_DP_PER_M = 1000f

class MechVrActivity : AppSystemActivity() {
  private val rig = PlayerRig()
  private val hands = HandSystem()

  // VRFeature defaults would let the SDK swallow stick left/right for its own turning and move the
  // player with hand microgestures; both fight MechLocomotionSystem, which owns the view origin.
  override fun registerFeatures(): List<SpatialFeature> =
      listOf(
          VRFeature(
              this,
              LocomotionControls.Right,
              false, // shouldConsumeLeftRightInput: keep stick bits for snap turn
              VrInputSystemType.INTERACTION_SDK,
              false, // handMicrogestureLocomotion
          ),
          ComposeFeature(),
      )

  override fun registerPanels(): List<PanelRegistration> =
      listOf(
          ComposeViewPanelRegistration(
              R.id.mech_bay_panel,
              composeViewCreator = { _, ctx -> ComposeView(ctx).apply { setContent { MechBayPanel() } } },
              settingsCreator = {
                UIPanelSettings(
                    shape = QuadShapeOptions(width = 1.9f, height = 1.1f),
                    style = PanelStyleOptions(themeResourceId = R.style.PanelAppThemeTransparent),
                    display = DpPerMeterDisplayOptions(dpPerMeter = UI_DP_PER_M),
                )
              },
          ),
          ComposeViewPanelRegistration(
              R.id.main_menu_panel,
              composeViewCreator = { _, ctx -> ComposeView(ctx).apply { setContent { MainMenuPanel() } } },
              settingsCreator = {
                UIPanelSettings(
                    shape = QuadShapeOptions(width = LobbyLayout.MENU_W, height = LobbyLayout.MENU_H),
                    style = PanelStyleOptions(themeResourceId = R.style.PanelAppThemeTransparent),
                    display = DpPerMeterDisplayOptions(dpPerMeter = UI_DP_PER_M),
                )
              },
          ),
          ComposeViewPanelRegistration(
              R.id.terminal_panel,
              composeViewCreator = { _, ctx -> ComposeView(ctx).apply { setContent { TerminalPanel() } } },
              settingsCreator = {
                UIPanelSettings(
                    shape = QuadShapeOptions(width = LobbyLayout.TERMINAL_W, height = LobbyLayout.TERMINAL_H),
                    style = PanelStyleOptions(themeResourceId = R.style.PanelAppThemeTransparent),
                    display = DpPerMeterDisplayOptions(dpPerMeter = UI_DP_PER_M),
                )
              },
          ),
          ComposeViewPanelRegistration(
              R.id.hud_panel,
              composeViewCreator = { _, ctx -> ComposeView(ctx).apply { setContent { HudPanel() } } },
              settingsCreator = {
                UIPanelSettings(
                    shape = QuadShapeOptions(width = 0.98f, height = 0.56f),
                    style = PanelStyleOptions(themeResourceId = R.style.PanelAppThemeTransparent),
                    display = DpPerMeterDisplayOptions(),
                )
              },
          ),
          ComposeViewPanelRegistration(
              R.id.roster_panel,
              composeViewCreator = { _, ctx -> ComposeView(ctx).apply { setContent { RosterPanel() } } },
              settingsCreator = {
                UIPanelSettings(
                    shape = QuadShapeOptions(width = LobbyLayout.BOARD_W, height = LobbyLayout.BOARD_H),
                    style = PanelStyleOptions(themeResourceId = R.style.PanelAppThemeTransparent),
                    display = DpPerMeterDisplayOptions(dpPerMeter = UI_DP_PER_M),
                )
              },
          ),
      )

  private var game: GameSystem? = null

  override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    Settings.init(this)
    com.mechbuilder.vr.career.Profile.init(this)
    PartCatalog.load(this)
    Sfx.init(this)

    // our own walking/turning replaces the SDK's teleport locomotion
    systemManager.unregisterSystem<LocomotionSystem>()

    systemManager.registerSystem(MechLocomotionSystem(rig))
    systemManager.registerSystem(WheelMenuSystem())
    val bay = MechBaySystem(this, rig) { rig.apply(scene) }
    systemManager.registerSystem(bay)
    val g = GameSystem(this, rig, bay)
    game = g
    systemManager.registerSystem(g)
    // hands and tools last, after everything that moves the play space this frame (see RigMotion)
    systemManager.registerSystem(hands)
    systemManager.registerSystem(ToolSystem())
    systemManager.registerSystem(com.mechbuilder.vr.fx.WeatherSystem())
    systemManager.registerSystem(ComfortSystem())
  }

  override fun onSceneReady() {
    super.onSceneReady()

    scene.setReferenceSpace(ReferenceSpace.LOCAL_FLOOR) // y = 0 is the real floor
    scene.setLightingEnvironment(
        ambientColor = Vector3(0.35f),
        sunColor = Vector3(6.0f, 5.8f, 5.4f),
        sunDirection = -Vector3(1.0f, 3.0f, -2.0f),
        environmentIntensity = 0.6f,
    )
    scene.updateIBLEnvironment("environment.env")

    // our hands replace the default controller / hand models
    val avatar = systemManager.findSystem<AvatarSystem>()
    avatar.setShowControllers(false)
    avatar.setShowHands(false)

    Haptics.spatial = spatial
    rig.apply(scene)
    hands.createEntities() // GameSystem builds the hangar and the menu on its first frame
  }

  /** The analog stick path for walking/turning; falls back to digital bits if no events arrive. */
  override fun dispatchGenericMotionEvent(event: MotionEvent): Boolean {
    Sticks.feed(event)
    return super.dispatchGenericMotionEvent(event)
  }

  override fun onDestroy() {
    Haptics.spatial = null
    game?.shutdown()
    Sfx.release()
    super.onDestroy()
  }
}
