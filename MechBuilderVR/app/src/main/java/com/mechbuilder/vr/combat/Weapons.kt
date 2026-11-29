package com.mechbuilder.vr.combat

import com.mechbuilder.vr.mech.PartDef

/**
 * What a weapon part does when fired, read from its stats (stock parts) or worked out by the Weapon Malyu.
 * Every weapon now has a magazine: when it runs dry it reloads by itself, or early with reload().
 */
data class WeaponStats(
    val kind: String,
    val damage: Float,
    val rate: Float,       // shots per second
    val range: Float,
    val heat: Float,       // heat per shot
    val magazine: Int,     // 0 = no ammo (melee)
    val reload: Float,     // seconds
    val ammo: AmmoType,
    val pellets: Int,
    val spread: Float,
    val speed: Float,
    val charge: Float,     // seconds to fully charge (lance), 0 = fires on pull
) {
  fun spec(scale: Float, chargeFrac: Float = 1f) = ShotSpec(kind, damage * scale, range, ammo, pellets, spread, speed, chargeFrac)

  companion object {
    /** Default magazine and reload per kind, for stock parts that do not say. */
    private val MAG = mapOf(
        "gun" to (40 to 2.4f), "gatling" to (120 to 3.6f), "rail" to (4 to 3.2f), "missile" to (6 to 3.4f), "plasma" to (12 to 2.8f),
        "scatter" to (8 to 3.0f), "beam" to (60 to 2.6f), "grenade" to (8 to 3.0f), "mortar" to (6 to 3.8f), "flame" to (90 to 3.0f),
        "melee" to (0 to 0f), "arc" to (30 to 2.6f), "swarm" to (3 to 4.0f), "flak" to (10 to 3.0f), "lance" to (5 to 3.4f), "mine" to (4 to 3.5f),
    )

    fun of(p: PartDef): WeaponStats {
      val kind = p.meta.optString("fire", "gun")
      val ammo = AmmoType.of(p.meta.optString("ammo", "std"))
      val (m0, r0) = MAG[kind] ?: (30 to 2.5f)
      val gatling = p.id.contains("gatling") || p.id.contains("gunpod")
      val (mag, rel) = if (gatling && kind == "gun") MAG["gatling"]!! else (m0 to r0)
      val magazine = p.stat("mag", mag.toFloat()) * ammo.magazine
      return WeaponStats(
          kind = kind,
          damage = p.stat("damage"),
          rate = p.stat("rate"),
          range = p.stat("range", 100f),
          heat = p.stat("heat") * ammo.heat,
          magazine = if (kind == "melee") 0 else magazine.toInt().coerceAtLeast(1),
          reload = p.stat("reload", rel),
          ammo = ammo,
          pellets = p.stat("pellets", if (kind == "swarm") 6f else 1f).toInt(),
          spread = p.stat("spread", if (kind == "gun") 0.006f else 0f),
          speed = p.stat("speed", 1f) * ammo.speed,
          charge = p.stat("charge", if (kind == "lance") 1.2f else 0f),
      )
    }
  }
}

/** Rounds left in one weapon and its reload timer. Shared by the player's brain and the bots. */
class Magazine(var size: Int, var reloadTime: Float) {
  var left = size
  var reloading = 0f
    private set
  val empty get() = size > 0 && left <= 0
  val busy get() = reloading > 0f
  /** Called when a reload starts and when it finishes, for sounds and the HUD. */
  var onReload: ((Boolean) -> Unit)? = null

  /** Takes one round. False if the gun cannot fire right now. */
  fun take(): Boolean {
    if (size <= 0) return true
    if (reloading > 0f) return false
    if (left <= 0) { startReload(); return false }
    left--
    if (left <= 0) startReload()
    return true
  }

  fun startReload() {
    if (size <= 0 || reloading > 0f || left >= size) return
    reloading = reloadTime
    onReload?.invoke(true)
  }

  fun update(dt: Float) {
    if (reloading <= 0f) return
    reloading -= dt
    if (reloading <= 0f) { reloading = 0f; left = size; onReload?.invoke(false) }
  }

  fun refill() { left = size; reloading = 0f }
}
