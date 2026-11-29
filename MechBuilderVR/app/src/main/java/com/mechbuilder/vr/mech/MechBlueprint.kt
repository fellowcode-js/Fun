package com.mechbuilder.vr.mech

import android.content.Context
import org.json.JSONObject
import java.io.File

/** The three recolourable paint layers. Colours are 0xAARRGGBB. */
data class PaintScheme(
    val primary: Int = 0xFFF87010.toInt(),
    val secondary: Int = 0xFF333B47.toInt(),
    val accent: Int = 0xFFFACC1A.toInt(),
)

/** Stretch of one part along width (x), height (y) and length (z). 1 = as modelled. */
data class PartScale(val x: Float = 1f, val y: Float = 1f, val z: Float = 1f) {
  fun times(o: PartScale) = PartScale(x * o.x, y * o.y, z * o.z)
  val volume get() = x * y * z
  val average get() = (x + y + z) / 3f
  companion object {
    const val MIN = 0.6f
    const val MAX = 1.6f
  }
}

/**
 * A complete mech design: which part sits in each slot, how each one is stretched, plus the paint.
 * Immutable; every change makes a new blueprint, so the bay can undo, compare or save them freely.
 */
data class MechBlueprint(
    val name: String = "New Mech",
    val parts: Map<Slot, String> = DEFAULT_PARTS,
    val scales: Map<Slot, PartScale> = emptyMap(),
    val paint: PaintScheme = PaintScheme(),
    val controls: List<ControlDef> = ControlDefaults.DEFAULT_CONTROLS,
    val script: String = ControlDefaults.DEFAULT_SCRIPT,
) {
  fun part(slot: Slot): PartDef? = PartCatalog[parts[slot]]
  fun scale(slot: Slot): PartScale = scales[slot] ?: PartScale()

  fun with(slot: Slot, partId: String?): MechBlueprint {
    val next = parts.toMutableMap()
    if (partId == null) next.remove(slot) else next[slot] = partId
    return copy(parts = next)
  }

  fun withScale(slot: Slot, s: PartScale) = copy(scales = scales + (slot to s))

  fun control(id: String): ControlDef? = controls.firstOrNull { it.id == id }
  fun withControl(c: ControlDef) = copy(controls = if (controls.any { it.id == c.id }) controls.map { if (it.id == c.id) c else it } else controls + c)
  fun withoutControl(id: String) = copy(controls = controls.filter { it.id != id })

  fun toJson(): JSONObject =
      JSONObject().apply {
        put("name", name)
        put("parts", JSONObject().apply { parts.forEach { (s, id) -> put(s.name, id) } })
        put("scales", JSONObject().apply {
          scales.forEach { (s, v) -> put(s.name, org.json.JSONArray(listOf(v.x.toDouble(), v.y.toDouble(), v.z.toDouble()))) }
        })
        put("paint", JSONObject().apply {
          put("primary", paint.primary); put("secondary", paint.secondary); put("accent", paint.accent)
        })
        put("controls", org.json.JSONArray().also { a -> controls.forEach { a.put(it.toJson()) } })
        put("script", script)
      }

  companion object {
    val DEFAULT_PARTS: Map<Slot, String> =
        mapOf(
            Slot.TORSO to "torso_frame", Slot.LEGS to "legs_biped", Slot.ARM_L to "arm_std", Slot.ARM_R to "arm_std",
            Slot.HEAD to "head_visor", Slot.SHOULDER_L to "sh_plate", Slot.SHOULDER_R to "sh_plate", Slot.BACK to "back_thrust",
            Slot.WEAPON_L to "wpn_autocannon", Slot.WEAPON_R to "wpn_missile",
            Slot.ACC_ROOF to "acc_antenna",
        )

    fun fromJson(o: JSONObject): MechBlueprint {
      val po = o.getJSONObject("parts")
      val parts = HashMap<Slot, String>()
      for (slot in Slot.values()) {
        val id = po.optString(slot.name, "")
        // silently drop parts that no longer exist (a deleted custom part, say)
        if (id.isNotEmpty() && PartCatalog[id] != null) parts[slot] = id
      }
      val scales = HashMap<Slot, PartScale>()
      o.optJSONObject("scales")?.let { so ->
        for (slot in Slot.values()) so.optJSONArray(slot.name)?.let {
          scales[slot] = PartScale(it.getDouble(0).toFloat(), it.getDouble(1).toFloat(), it.getDouble(2).toFloat())
        }
      }
      val pa = o.optJSONObject("paint")
      val d = PaintScheme()
      // older saves have no controls or script: give them the starter set
      val ca = o.optJSONArray("controls")
      val controls = if (ca == null) ControlDefaults.DEFAULT_CONTROLS else (0 until ca.length()).mapNotNull { ControlDef.fromJson(ca.getJSONObject(it)) }
      return MechBlueprint(
          o.optString("name", "Mech"), parts, scales,
          PaintScheme(pa?.optInt("primary", d.primary) ?: d.primary, pa?.optInt("secondary", d.secondary) ?: d.secondary, pa?.optInt("accent", d.accent) ?: d.accent),
          controls, o.optString("script", if (ca == null) ControlDefaults.DEFAULT_SCRIPT else ""),
      )
    }
  }
}

/** Saves blueprints as one JSON file each in the app's private storage. */
object BlueprintStore {
  private fun dir(ctx: Context) = File(ctx.filesDir, "mechs").apply { mkdirs() }

  fun list(ctx: Context): List<String> =
      dir(ctx).listFiles { f -> f.extension == "json" }?.map { it.nameWithoutExtension }?.sorted() ?: emptyList()

  fun save(ctx: Context, bp: MechBlueprint) {
    val safe = bp.name.replace(Regex("[^A-Za-z0-9 _-]"), "_").ifBlank { "Mech" }
    File(dir(ctx), "$safe.json").writeText(bp.copy(name = safe).toJson().toString(2))
  }

  fun load(ctx: Context, name: String): MechBlueprint? =
      runCatching { MechBlueprint.fromJson(JSONObject(File(dir(ctx), "$name.json").readText())) }.getOrNull()
}
