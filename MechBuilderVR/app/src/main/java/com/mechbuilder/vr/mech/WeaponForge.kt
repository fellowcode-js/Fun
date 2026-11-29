package com.mechbuilder.vr.mech

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.mechbuilder.vr.VrConfig
import com.mechbuilder.vr.combat.AmmoType
import com.meta.spatial.core.Vector3
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** A weapon built in the Weapon Malyu: one module of each kind plus a round type. */
data class WeaponDesign(
    val id: String,
    val name: String,
    val frame: String = "carbine",
    val barrel: String = "standard",
    val mag: String = "standard",
    val muzzle: String = "none",
    val sight: String = "iron",
    val ammo: String = "std",
) {
  fun toJson() = JSONObject().put("id", id).put("name", name).put("frame", frame).put("barrel", barrel).put("mag", mag)
      .put("muzzle", muzzle).put("sight", sight).put("ammo", ammo)

  companion object {
    fun fromJson(o: JSONObject) = WeaponDesign(
        o.getString("id"), o.optString("name", "Malyu gun").take(24), o.optString("frame", "carbine"), o.optString("barrel", "standard"),
        o.optString("mag", "standard"), o.optString("muzzle", "none"), o.optString("sight", "iron"), o.optString("ammo", "std"),
    )
  }
}

/**
 * One choice in a module slot. [mul] multiplies frame stats (damage, rate, range, heat, mag, reload, spread, speed),
 * [add] adds to mass and power. [length] is how far the piece extends forward (barrels and muzzles), in metres.
 */
class ForgeMod(val id: String, val label: String, val blurb: String, val mul: Map<String, Float> = emptyMap(), val add: Map<String, Float> = emptyMap(), val length: Float = 0f)

/** A receiver: decides what kind of weapon it is and its base numbers. */
class ForgeFrame(val id: String, val label: String, val blurb: String, val kind: String, val base: Map<String, Float>)

/**
 * The Weapon Malyu: catalogue of modules, the maths that turns a design into stats, and the module layout for drawing.
 * Module models live in assets/forge (modeling/build_forge.py). Positions are glTF space with the grip at the origin
 * and the muzzle toward -Z, the same as every stock weapon.
 */
object Forge {
  val FRAMES = listOf(
      ForgeFrame("carbine", "Carbine", "Fast, light, accurate. A good all-rounder.", "gun",
          mapOf("damage" to 13f, "rate" to 7.5f, "range" to 130f, "heat" to 2.6f, "mag" to 30f, "reload" to 2.2f, "spread" to 0.008f, "pellets" to 1f, "mass" to 2.6f, "power" to -10f)),
      ForgeFrame("battle", "Battle rifle", "Heavy single shots that reach far.", "gun",
          mapOf("damage" to 28f, "rate" to 2.8f, "range" to 180f, "heat" to 4.5f, "mag" to 14f, "reload" to 2.6f, "spread" to 0.003f, "pellets" to 1f, "mass" to 3.4f, "power" to -12f)),
      ForgeFrame("shotgun", "Breacher", "Eight pellets a pull. Brutal up close.", "gun",
          mapOf("damage" to 9f, "rate" to 1.3f, "range" to 60f, "heat" to 7f, "mag" to 8f, "reload" to 3f, "spread" to 0.085f, "pellets" to 8f, "mass" to 3f, "power" to -9f)),
      ForgeFrame("launcher", "Launcher", "Rockets with a blast. Locks on with a smart sight.", "missile",
          mapOf("damage" to 42f, "rate" to 1f, "range" to 230f, "heat" to 10f, "mag" to 4f, "reload" to 3.6f, "spread" to 0f, "pellets" to 1f, "mass" to 3.8f, "power" to -8f)),
      ForgeFrame("energy", "Plasma core", "Slow bolts that splash and burn power.", "plasma",
          mapOf("damage" to 40f, "rate" to 1.5f, "range" to 180f, "heat" to 17f, "mag" to 10f, "reload" to 2.8f, "spread" to 0f, "pellets" to 1f, "mass" to 4.2f, "power" to -40f)),
      ForgeFrame("coil", "Coil driver", "Hit-scan rail. Huge damage, slow, hot.", "rail",
          mapOf("damage" to 120f, "rate" to 0.45f, "range" to 420f, "heat" to 38f, "mag" to 3f, "reload" to 3.5f, "spread" to 0f, "pellets" to 1f, "mass" to 4.6f, "power" to -55f)),
      ForgeFrame("lance", "Charge lance", "Hold to charge, release to fire a beam.", "lance",
          mapOf("damage" to 150f, "rate" to 0.6f, "range" to 300f, "heat" to 32f, "mag" to 5f, "reload" to 3.4f, "spread" to 0f, "pellets" to 1f, "mass" to 4.8f, "power" to -50f, "charge" to 1.2f)),
  )
  val BARRELS = listOf(
      ForgeMod("short", "Short", "Faster handling, shorter reach, wider spread.", mapOf("range" to 0.75f, "spread" to 1.4f, "rate" to 1.1f, "speed" to 0.85f, "damage" to 0.95f), mapOf("mass" to -0.4f), 0.55f),
      ForgeMod("standard", "Standard", "No surprises.", emptyMap(), emptyMap(), 1.0f),
      ForgeMod("long", "Long", "+35 % range, tight grouping, faster rounds.", mapOf("range" to 1.35f, "spread" to 0.6f, "rate" to 0.92f, "speed" to 1.3f, "damage" to 1.05f), mapOf("mass" to 0.8f), 1.6f),
      ForgeMod("twin", "Twin", "Two barrels: +70 % fire rate, much hotter.", mapOf("rate" to 1.7f, "heat" to 1.5f, "spread" to 1.15f, "damage" to 0.9f), mapOf("mass" to 1.4f, "power" to -6f), 1.0f),
  )
  val MAGS = listOf(
      ForgeMod("small", "Compact", "Smaller magazine, quick reloads.", mapOf("mag" to 0.6f, "reload" to 0.7f), mapOf("mass" to -0.3f)),
      ForgeMod("standard", "Standard", "Balanced.", emptyMap()),
      ForgeMod("drum", "Drum", "Twice the rounds, slower to reload.", mapOf("mag" to 2.2f, "reload" to 1.45f), mapOf("mass" to 1.2f)),
      ForgeMod("belt", "Belt box", "Huge capacity, very slow reload.", mapOf("mag" to 3.5f, "reload" to 2.1f, "rate" to 1.05f), mapOf("mass" to 2f)),
  )
  val MUZZLES = listOf(
      ForgeMod("none", "None", "Bare barrel."),
      ForgeMod("brake", "Muzzle brake", "-30 % spread.", mapOf("spread" to 0.7f, "heat" to 1.08f), mapOf("mass" to 0.2f), 0.28f),
      ForgeMod("suppressor", "Suppressor", "Runs 20 % cooler, slightly weaker.", mapOf("damage" to 0.92f, "heat" to 0.8f), mapOf("mass" to 0.3f), 0.45f),
      ForgeMod("choke", "Choke", "Tightens pellet spread a lot.", mapOf("spread" to 0.55f, "range" to 1.15f), mapOf("mass" to 0.2f), 0.25f),
      ForgeMod("amp", "Amplifier", "+15 % damage, a bit slower, hotter, draws power.", mapOf("damage" to 1.15f, "rate" to 0.85f, "heat" to 1.2f), mapOf("mass" to 0.4f, "power" to -10f), 0.35f),
  )
  val SIGHTS = listOf(
      ForgeMod("iron", "Iron sights", "Nothing extra."),
      ForgeMod("scope", "Scope", "+10 % range, tighter spread.", mapOf("spread" to 0.8f, "range" to 1.1f), mapOf("mass" to 0.2f)),
      ForgeMod("smart", "Smart sight", "Missiles home on your lock; easier aim for everything else.", emptyMap(), mapOf("mass" to 0.3f, "power" to -5f)),
  )

  // where the modules attach on every frame (glTF, metres)
  val BARREL_AT = Vector3(0f, 0.06f, -0.78f)
  val MAG_AT = Vector3(0f, -0.2f, -0.28f)
  val SIGHT_AT = Vector3(0f, 0.27f, -0.18f)

  fun frame(id: String) = FRAMES.firstOrNull { it.id == id } ?: FRAMES[0]
  private fun mod(list: List<ForgeMod>, id: String) = list.firstOrNull { it.id == id } ?: list[0]

  /** The finished numbers for a design (per shot damage, shots per second, range ...). */
  fun stats(d: WeaponDesign): Map<String, Float> {
    val f = frame(d.frame)
    val mods = listOf(mod(BARRELS, d.barrel), mod(MAGS, d.mag), mod(MUZZLES, d.muzzle), mod(SIGHTS, d.sight))
    val out = HashMap(f.base)
    out["speed"] = 1f
    for (m in mods) {
      m.mul.forEach { (k, v) -> out[k] = (out[k] ?: 1f) * v }
      m.add.forEach { (k, v) -> out[k] = (out[k] ?: 0f) + v }
    }
    val ammo = AmmoType.of(d.ammo)
    out["mag"] = (out["mag"] ?: 1f).coerceAtLeast(1f)
    out["armor"] = 0f
    out["dps"] = (out["damage"] ?: 0f) * (out["pellets"] ?: 1f) * (out["rate"] ?: 0f) * ammo.damage
    return out
  }

  /** Muzzle position (glTF) for the assembled weapon. */
  fun muzzle(d: WeaponDesign): Vector3 {
    val len = mod(BARRELS, d.barrel).length + mod(MUZZLES, d.muzzle).length
    return Vector3(0f, BARREL_AT.y, BARREL_AT.z - len)
  }

  /** Which module models go where, for drawing (paths under assets/, glTF offsets). */
  fun layout(d: WeaponDesign): List<Pair<String, Vector3>> {
    val out = ArrayList<Pair<String, Vector3>>()
    out += "forge/frame_${frame(d.frame).id}.glb" to Vector3(0f, 0f, 0f)
    val b = mod(BARRELS, d.barrel)
    out += "forge/barrel_${b.id}.glb" to BARREL_AT
    out += "forge/mag_${mod(MAGS, d.mag).id}.glb" to MAG_AT
    val m = mod(MUZZLES, d.muzzle)
    if (m.id != "none") out += "forge/muzzle_${m.id}.glb" to Vector3(0f, BARREL_AT.y, BARREL_AT.z - b.length)
    val s = mod(SIGHTS, d.sight)
    if (s.id != "iron") out += "forge/sight_${s.id}.glb" to SIGHT_AT
    return out
  }

  /** Makes the design a weapon part the bay, the stats and the brain understand. */
  fun toPart(d: WeaponDesign): PartDef {
    val st = stats(d)
    val mz = muzzle(d)
    val meta = JSONObject()
        .put("fire", frame(d.frame).kind)
        .put("ammo", d.ammo)
        .put("muzzle", JSONArray(listOf(mz.x.toDouble(), mz.y.toDouble(), mz.z.toDouble())))
        .put("smart", d.sight == "smart")
    val desc = "${frame(d.frame).label}, ${mod(BARRELS, d.barrel).label.lowercase()} barrel, ${AmmoType.of(d.ammo).label.lowercase()} rounds"
    return PartDef(d.id, d.name, "weapon", desc, "", emptyMap(), st, meta, null, d)
  }

  fun options(slot: String): List<Pair<String, String>> = when (slot) {
    "frame" -> FRAMES.map { it.id to it.label }
    "barrel" -> BARRELS.map { it.id to it.label }
    "mag" -> MAGS.map { it.id to it.label }
    "muzzle" -> MUZZLES.map { it.id to it.label }
    "sight" -> SIGHTS.map { it.id to it.label }
    else -> AmmoType.values().map { it.id to it.label }
  }

  fun blurb(slot: String, id: String): String = when (slot) {
    "frame" -> frame(id).blurb
    "barrel" -> mod(BARRELS, id).blurb
    "mag" -> mod(MAGS, id).blurb
    "muzzle" -> mod(MUZZLES, id).blurb
    "sight" -> mod(SIGHTS, id).blurb
    else -> AmmoType.of(id).blurb
  }

  // ---- editor state (the Forge page of the bay panel) --------------------------------------------

  var draft by mutableStateOf<WeaponDesign?>(null)
  var designs by mutableStateOf(listOf<WeaponDesign>())
  var version by mutableIntStateOf(0)
  var note by mutableStateOf("")
  private val NAMES = listOf("Hammerhead", "Wasp", "Longbow", "Breaker", "Halo", "Viper", "Tempest", "Rook", "Brute", "Needle")

  fun refresh(ctx: Context) { designs = ForgeStore.loadAll(ctx) }
  fun newDesign() { draft = WeaponDesign("", NAMES.random()); note = ""; version++ }
  fun edit(d: WeaponDesign) { draft = d; note = ""; version++ }
  fun close() { draft = null; version++ }
  fun set(slot: String, id: String) {
    val d = draft ?: return
    draft = when (slot) {
      "frame" -> d.copy(frame = id); "barrel" -> d.copy(barrel = id); "mag" -> d.copy(mag = id)
      "muzzle" -> d.copy(muzzle = id); "sight" -> d.copy(sight = id); else -> d.copy(ammo = id)
    }
    version++
  }
  fun rename() { draft = draft?.copy(name = NAMES.random()); version++ }

  fun save(ctx: Context): WeaponDesign? {
    val d = draft ?: return null
    val withId = if (d.id.isEmpty()) d.copy(id = ForgeStore.newId()) else d
    ForgeStore.save(ctx, withId)
    PartCatalog.reloadCustom(ctx)
    refresh(ctx)
    draft = withId
    note = "Saved. Equip it below or pick it in a weapon slot."
    BayState.geometryVersion++
    return withId
  }

  fun equip(ctx: Context, slot: Slot) {
    val d = save(ctx) ?: return
    BayState.pick(slot, d.id)
    note = "Equipped on ${slot.label}."
  }

  fun delete(ctx: Context, id: String) {
    ForgeStore.delete(ctx, id)
    PartCatalog.reloadCustom(ctx)
    refresh(ctx)
    var bp = BayState.blueprint
    bp.parts.filterValues { it == id }.keys.forEach { bp = bp.with(it, null) }
    BayState.replace(bp)
    if (draft?.id == id) close()
  }
}

/** Forged weapons on disk (files/weapons/<id>.json). */
object ForgeStore {
  private fun dir(ctx: Context) = File(ctx.filesDir, "weapons").apply { mkdirs() }
  fun loadAll(ctx: Context): List<WeaponDesign> =
      dir(ctx).listFiles { f -> f.extension == "json" }?.sortedBy { it.lastModified() }
          ?.mapNotNull { runCatching { WeaponDesign.fromJson(JSONObject(it.readText())) }.getOrNull() } ?: emptyList()
  fun save(ctx: Context, d: WeaponDesign) = File(dir(ctx), "${d.id}.json").writeText(d.toJson().toString())
  fun delete(ctx: Context, id: String) { File(dir(ctx), "$id.json").delete() }
  fun newId() = "forge_" + System.currentTimeMillis().toString(36)
}
