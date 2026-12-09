package com.mechbuilder.vr.combat

import com.meta.spatial.core.Color4

/**
 * Round types. Every weapon fires one; the Weapon Malyu lets you pick it, stock weapons use STANDARD.
 * Multipliers apply to the weapon's base damage. Shield and armour are handled separately so armour-piercing
 * rounds shred hulls but bounce off shields, and EMP does the opposite.
 */
enum class AmmoType(
    val id: String,
    val label: String,
    val blurb: String,
    val damage: Float = 1f,      // base multiplier
    val vsShield: Float = 1f,    // extra multiplier while the target's shield is up
    val vsArmor: Float = 1f,     // extra multiplier on hull damage
    val splash: Float = 0f,      // blast radius added to non-explosive shots (metres)
    val burn: Float = 0f,        // damage per second for 3 s after a hit
    val heatOnHit: Float = 0f,   // heat added to the target's weapons
    val speed: Float = 1f,       // projectile speed multiplier
    val heat: Float = 1f,        // shooter heat multiplier
    val magazine: Float = 1f,    // magazine size multiplier
    val tint: Color4? = null,    // tracer colour (null = weapon default)
) {
  STANDARD("std", "Standard", "Balanced ball rounds."),
  AP("ap", "Armour-piercing", "+35 % vs hull, -40 % vs shields. Faster.", damage = 1f, vsShield = 0.6f, vsArmor = 1.35f, speed = 1.25f,
      tint = Color4(0.85f, 0.9f, 1f, 1f)),
  HE("he", "High-explosive", "Small blast on impact, -15 % direct damage, smaller mags.", damage = 0.85f, splash = 2.5f, magazine = 0.75f,
      tint = Color4(1f, 0.55f, 0.15f, 1f)),
  INCENDIARY("inc", "Incendiary", "Sets the hit part burning for 3 s. Runs hot.", damage = 0.85f, burn = 6f, heat = 1.25f,
      tint = Color4(1f, 0.35f, 0.05f, 1f)),
  EMP("emp", "EMP", "Triple damage to shields, overheats the target. Weak vs hull.", damage = 0.7f, vsShield = 3f, vsArmor = 0.6f, heatOnHit = 6f,
      tint = Color4(0.4f, 0.7f, 1f, 1f)),
  HOLLOW("hp", "Hollow-point", "+25 % damage, slower and drops off fast vs armour plating.", damage = 1.25f, vsArmor = 0.85f, speed = 0.8f,
      tint = Color4(1f, 0.95f, 0.6f, 1f)),
  ;

  companion object {
    fun of(id: String?) = values().firstOrNull { it.id == id } ?: STANDARD
  }
}

/** Everything a single trigger pull needs to know. Built from a stock part or a forged design. */
data class ShotSpec(
    val kind: String,          // gun, rail, missile, plasma, scatter, beam, grenade, mortar, flame, melee, arc, swarm, flak, lance, mine
    val damage: Float,
    val range: Float,
    val ammo: AmmoType = AmmoType.STANDARD,
    val pellets: Int = 1,
    val spread: Float = 0f,    // radians of random cone
    val speed: Float = 1f,     // projectile speed multiplier (barrel length, ammo)
    val charge: Float = 1f,    // 0..1 for charge weapons
    val aimDist: Float = 0f,   // metres to the aim point; arcing shells (mortar) land there. 0 = unknown
)
