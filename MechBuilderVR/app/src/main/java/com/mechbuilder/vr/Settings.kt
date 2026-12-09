package com.mechbuilder.vr

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/**
 * Player options, saved on the headset. Compose state, so the settings panel and the systems that read
 * them stay in sync. Call [init] once at startup; before that everything has its default.
 */
object Settings {
  private var prefs: android.content.SharedPreferences? = null

  /** Degrees per snap turn on the right stick. */
  var snapTurnDeg by mutableIntStateOf(30)
    private set
  /** In the mech: smooth turning instead of snap turning. */
  var mechSmoothTurn by mutableStateOf(true)
    private set
  /** Comfort vignette while moving or turning: 0 off, 1 light, 2 strong. */
  var vignette by mutableIntStateOf(1)
    private set
  /** Master volume 0..1. */
  var volume by mutableFloatStateOf(0.9f)
    private set
  /** Controller rumble: 0 off, 1 light, 2 full. */
  var haptics by mutableIntStateOf(2)
    private set

  /** Falling snow on Frost Rift. */
  var weather by mutableStateOf(true)
    private set

  val SNAP_CHOICES = listOf(15, 30, 45)
  val VIGNETTE_LABELS = listOf("Off", "Light", "Strong")
  val HAPTIC_LABELS = listOf("Off", "Light", "Full")

  fun init(context: Context) {
    val p = context.getSharedPreferences("mechvr_settings", Context.MODE_PRIVATE)
    prefs = p
    snapTurnDeg = p.getInt("snap", 30).takeIf { it in SNAP_CHOICES } ?: 30
    mechSmoothTurn = p.getBoolean("smooth", true)
    vignette = p.getInt("vignette", 1).coerceIn(0, 2)
    volume = p.getFloat("volume", 0.9f).coerceIn(0f, 1f)
    haptics = p.getInt("haptics", 2).coerceIn(0, 2)
    weather = p.getBoolean("weather", true)
    applyVolume()
  }

  private fun applyVolume() { com.mechbuilder.vr.fx.Sfx.master = volume }

  fun chooseSnapTurn(v: Int) { snapTurnDeg = v; prefs?.edit()?.putInt("snap", v)?.apply() }
  fun chooseMechSmoothTurn(v: Boolean) { mechSmoothTurn = v; prefs?.edit()?.putBoolean("smooth", v)?.apply() }
  fun chooseVignette(v: Int) { vignette = v.coerceIn(0, 2); prefs?.edit()?.putInt("vignette", vignette)?.apply() }
  fun chooseVolume(v: Float) { volume = v.coerceIn(0f, 1f); applyVolume(); prefs?.edit()?.putFloat("volume", volume)?.apply() }
  fun chooseWeather(v: Boolean) { weather = v; prefs?.edit()?.putBoolean("weather", v)?.apply() }
  fun chooseHaptics(v: Int) { haptics = v.coerceIn(0, 2); prefs?.edit()?.putInt("haptics", haptics)?.apply() }
}
