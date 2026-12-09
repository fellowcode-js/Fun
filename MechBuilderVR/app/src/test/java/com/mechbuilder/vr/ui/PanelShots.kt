package com.mechbuilder.vr.ui

import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.Box
import com.github.takahirom.roborazzi.captureRoboImage
import com.mechbuilder.vr.game.HudPanel
import com.mechbuilder.vr.game.LobbyLayout
import com.mechbuilder.vr.game.MainMenuPanel
import com.mechbuilder.vr.game.RosterPanel
import com.mechbuilder.vr.game.TerminalPanel
import com.mechbuilder.vr.mech.MechBayPanel
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * Renders each in-headset panel at its real size (the SDK default is 500 dp per metre) so the UI can
 * be reviewed without a headset. Output: app/build/outputs/roborazzi/<name>.png
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w3200dp-h1800dp-mdpi")
class PanelShots {
  @get:Rule val rule = createComposeRule()

  private fun shot(name: String, wM: Float, hM: Float, dpm: Float = com.mechbuilder.vr.UI_DP_PER_M, content: @Composable () -> Unit) {
    rule.setContent { Box(Modifier.size((wM * dpm).dp, (hM * dpm).dp)) { content() } }
    rule.onRoot().captureRoboImage("build/outputs/roborazzi/$name.png")
  }

  @Test fun mainMenu() = shot("main_menu", LobbyLayout.MENU_W, LobbyLayout.MENU_H) { MainMenuPanel() }
  @Test fun terminal() = shot("terminal", LobbyLayout.TERMINAL_W, LobbyLayout.TERMINAL_H) { TerminalPanel() }
  @Test fun roster() = shot("roster", LobbyLayout.BOARD_W, LobbyLayout.BOARD_H) { RosterPanel() }
  @Test fun hud() = shot("hud", 0.98f, 0.56f, DP_PER_M) { HudPanel() }
  @Test fun mechBay() = shot("mech_bay", 1.9f, 1.1f) { MechBayPanel() }

  @Test fun settings() {
    com.mechbuilder.vr.game.GameState.menuPage = com.mechbuilder.vr.game.MenuPage.SETTINGS
    shot("settings", LobbyLayout.MENU_W, LobbyLayout.MENU_H) { MainMenuPanel() }
    com.mechbuilder.vr.game.GameState.menuPage = com.mechbuilder.vr.game.MenuPage.LOBBY
  }

  @Test fun career() {
    com.mechbuilder.vr.career.Contracts.roll(20_800L)
    com.mechbuilder.vr.game.GameState.menuPage = com.mechbuilder.vr.game.MenuPage.CAREER
    shot("career", LobbyLayout.MENU_W, LobbyLayout.MENU_H) { MainMenuPanel() }
    com.mechbuilder.vr.game.GameState.menuPage = com.mechbuilder.vr.game.MenuPage.LOBBY
  }

  @Test fun bayParts() {
    val ctx = androidx.test.core.app.ApplicationProvider.getApplicationContext<android.content.Context>()
    com.mechbuilder.vr.mech.PartCatalog.load(ctx)
    com.mechbuilder.vr.mech.BayState.open(com.mechbuilder.vr.mech.Slot.WEAPON_R)
    shot("bay_parts", 1.9f, 1.1f) { MechBayPanel() }
  }

  @Test fun bayPaint() {
    com.mechbuilder.vr.mech.BayState.page = com.mechbuilder.vr.mech.BayState.Page.PAINT
    shot("bay_paint", 1.9f, 1.1f) { MechBayPanel() }
  }

  companion object { const val DP_PER_M = 500f }
}
