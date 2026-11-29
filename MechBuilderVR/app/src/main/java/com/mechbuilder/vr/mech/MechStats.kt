package com.mechbuilder.vr.mech

import kotlin.math.max
import kotlin.math.sqrt

/** What a blueprint adds up to. Pure maths, no engine calls, so it is easy to unit test. */
data class MechStats(
    val mass: Float,
    val load: Float, // mass the legs have to carry (everything except the legs)
    val capacity: Float,
    val armor: Float,
    val powerBalance: Float, // reactor output minus everything that draws power
    val heatCapacity: Float,
    val heatPerSecond: Float,
    val topSpeed: Float,
    val sensorRange: Float,
    val damagePerSecond: Float,
    val shield: Float,
    val canJump: Boolean,
    val height: Float,
    val problems: List<String>,
    val warnings: List<String>,
) {
  val deployable get() = problems.isEmpty()
}

object StatCalc {
  private val SHOOTERS = listOf(Slot.WEAPON_L, Slot.WEAPON_R, Slot.SHOULDER_L, Slot.SHOULDER_R, Slot.BACK)

  fun compute(bp: MechBlueprint): MechStats {
    val problems = mutableListOf<String>()
    val warnings = mutableListOf<String>()
    val torso = bp.part(Slot.TORSO)
    val legs = bp.part(Slot.LEGS)
    if (torso == null) problems += "Needs a cockpit."
    if (legs == null) problems += "Needs legs or tracks."

    var mass = 0f; var armor = 0f; var power = 0f; var heatCap = 0f; var sensor = 0f
    var shield = 0f; var jump = false; var loadMass = 0f; var sensorBonus = 0f
    for (slot in Slot.values()) {
      val p = bp.part(slot) ?: continue
      // a weapon needs its arm
      if (slot == Slot.WEAPON_L && bp.part(Slot.ARM_L) == null) continue
      if (slot == Slot.WEAPON_R && bp.part(Slot.ARM_R) == null) continue
      val sc = bp.scale(slot)
      val m = p.stat("mass") * sc.volume
      mass += m
      if (slot != Slot.LEGS) loadMass += m
      armor += p.stat("armor") * sc.average
      power += p.stat("power") * sc.volume.coerceAtLeast(0.5f)
      heatCap += p.stat("heatCap") * sc.average
      if (p.category == "accessory") sensorBonus += p.stat("sensor") else sensor = max(sensor, p.stat("sensor") * sc.average)
      shield += p.stat("shield")
      if (p.stat("jump") > 0f) jump = true
    }
    if ((bp.part(Slot.WEAPON_L) != null && bp.part(Slot.ARM_L) == null) || (bp.part(Slot.WEAPON_R) != null && bp.part(Slot.ARM_R) == null)) {
      warnings += "A weapon needs an arm on that side."
    }

    val lsc = bp.scale(Slot.LEGS)
    val capacity = (legs?.stat("capacity") ?: 0f) * lsc.x * lsc.z
    val ratio = if (capacity > 0f) loadMass / capacity else 0f
    val baseSpeed = (legs?.stat("speed") ?: 0f) * sqrt(lsc.y)
    val speed = when {
      capacity <= 0f -> 0f
      ratio <= 1f -> baseSpeed * (1f - 0.25f * ratio)
      else -> baseSpeed * max(0.1f, 0.75f - (ratio - 1f) * 1.5f)
    }
    if (ratio > 1.25f) problems += "Too heavy for these legs (%.0f / %.0f).".format(loadMass, capacity)
    else if (ratio > 1f) warnings += "Overloaded: slow and unstable."
    if (power < 0f) problems += "Not enough power (%.0f). Bigger reactor or drop something.".format(power)
    else if (power < 20f && torso != null) warnings += "Power is nearly maxed."

    var dps = 0f; var heatPerSec = 0f
    for (slot in SHOOTERS) {
      val p = bp.part(slot) ?: continue
      if ((slot == Slot.WEAPON_L && bp.part(Slot.ARM_L) == null) || (slot == Slot.WEAPON_R && bp.part(Slot.ARM_R) == null)) continue
      val k = bp.scale(slot).average
      dps += p.stat("damage") * k * p.stat("rate")
      heatPerSec += max(0f, p.stat("heat")) * p.stat("rate")
    }
    if (heatPerSec > heatCap * 0.6f && heatCap > 0f) warnings += "Sustained fire will overheat."

    val height = ((legs?.meta?.optDouble("height", 2.3) ?: 0.0).toFloat() * lsc.y) +
        ((torso?.meta?.optDouble("height", 1.7) ?: 0.0).toFloat() * bp.scale(Slot.TORSO).y)

    return MechStats(
        mass = mass, load = loadMass, capacity = capacity, armor = armor, powerBalance = power,
        heatCapacity = heatCap, heatPerSecond = heatPerSec, topSpeed = speed, sensorRange = sensor + sensorBonus,
        damagePerSecond = dps, shield = shield, canJump = jump, height = height, problems = problems, warnings = warnings,
    )
  }
}
