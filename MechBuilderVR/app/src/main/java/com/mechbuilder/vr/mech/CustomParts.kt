package com.mechbuilder.vr.mech

import android.content.Context
import com.meta.spatial.core.Vector3
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** The shapes the part builder can place. Each has a `.glb` per paint layer in assets/prims. */
enum class ShapeType(val id: String, val label: String, val volumeFactor: Float) {
  BOX("box", "Box", 1f),
  CYLINDER("cylinder", "Cylinder", (PI / 4).toFloat()),
  SPHERE("sphere", "Sphere", (PI / 6).toFloat()),
  CONE("cone", "Cone", (PI / 12).toFloat()),
  WEDGE("wedge", "Wedge", 0.5f),
  PYRAMID("pyramid", "Pyramid", 1f / 3f),
  TORUS("torus", "Ring", 0.2f),
  CAPSULE("capsule", "Capsule", 0.6f),
  HEX("hex", "Hex", 0.8f),
  DOME("dome", "Dome", (PI / 12).toFloat()),
  TUBE("tube", "Pipe", 0.28f),
}

/** Which material a shape uses. The first three follow the mech's paint scheme. */
enum class PaintLayer(val id: String, val label: String, val argb: Int, val painted: Boolean) {
  PRIMARY("primary", "Primary", 0xFFF87010.toInt(), true),
  SECONDARY("secondary", "Secondary", 0xFF333B47.toInt(), true),
  ACCENT("accent", "Accent", 0xFFFACC1A.toInt(), true),
  STEEL("steel", "Steel", 0xFF9AA0A8.toInt(), false),
  DARK("dark", "Dark", 0xFF202327.toInt(), false),
  GLOW_CYAN("glow_cyan", "Cyan glow", 0xFF1AD9FF.toInt(), false),
  GLOW_HOT("glow_hot", "Hot glow", 0xFFFF7319.toInt(), false),
  GLOW_RED("glow_red", "Red glow", 0xFFFF1F1A.toInt(), false),
}

/** What a shape does when the variable it is linked to changes. */
enum class Act(val id: String, val label: String) {
  NONE("none", "Nothing"),
  MOVE_X("mx", "Slide sideways"), MOVE_Y("my", "Slide up/down"), MOVE_Z("mz", "Slide forward"),
  TURN_X("tx", "Swing (tilt)"), TURN_Y("ty", "Swing (turn)"), TURN_Z("tz", "Swing (roll)"),
  SPIN_X("sx", "Spin X"), SPIN_Y("sy", "Spin Y"), SPIN_Z("sz", "Spin Z"),
  GROW("grow", "Grow"), SHOW("show", "Show when on"), HIDE("hide", "Hide when on"),
}

/** One primitive in a custom part. Coordinates are in Spatial SDK space: +Z is forward, +Y up, right-handed parts are authored on +X. */
data class Shape(
    val type: ShapeType,
    val layer: PaintLayer,
    val pos: Vector3,
    val rot: Vector3, // pitch, yaw, roll in degrees
    val size: Vector3, // metres along each local axis
    val chan: String = "", // the script variable this shape follows ("" = fixed)
    val act: Act = Act.NONE,
    val amount: Float = 0.3f, // metres, degrees, degrees per second or scale, per 1.0 of the variable
    val pivot: Vector3 = Vector3(0f, 0f, 0f), // hinge point for swings, relative to the shape's centre
) {
  val animated get() = act != Act.NONE && chan.isNotEmpty()

  fun volume() = abs(size.x * size.y * size.z) * type.volumeFactor
  fun surface() = 2f * (size.x * size.y + size.y * size.z + size.x * size.z) * 0.7f
  fun toJson() = JSONObject().apply {
    put("t", type.id); put("l", layer.id)
    put("p", JSONArray(listOf(pos.x, pos.y, pos.z).map { it.toDouble() }))
    put("r", JSONArray(listOf(rot.x, rot.y, rot.z).map { it.toDouble() }))
    put("s", JSONArray(listOf(size.x, size.y, size.z).map { it.toDouble() }))
    if (animated) {
      put("c", chan); put("a", act.id); put("m", amount.toDouble())
      put("v", JSONArray(listOf(pivot.x, pivot.y, pivot.z).map { it.toDouble() }))
    }
  }

  companion object {
    private fun v(a: JSONArray) = Vector3(a.getDouble(0).toFloat(), a.getDouble(1).toFloat(), a.getDouble(2).toFloat())
    fun fromJson(o: JSONObject): Shape? {
      val t = ShapeType.values().firstOrNull { it.id == o.optString("t") } ?: return null
      val l = PaintLayer.values().firstOrNull { it.id == o.optString("l") } ?: PaintLayer.PRIMARY
      val act = Act.values().firstOrNull { it.id == o.optString("a") } ?: Act.NONE
      val pivot = o.optJSONArray("v")?.let { v(it) } ?: Vector3(0f, 0f, 0f)
      return Shape(
          t, l, v(o.getJSONArray("p")), v(o.getJSONArray("r")), v(o.getJSONArray("s")),
          o.optString("c", ""), act, o.optDouble("m", 0.3).toFloat(), pivot,
      )
    }
  }
}

/** A part the player built. Saved as JSON; shows up in the bay next to the built-in parts. */
data class CustomPartData(
    val id: String,
    val name: String,
    val category: String, // torso, legs, arm, head, shoulder, back, weapon, accessory
    val shapes: List<Shape>,
    val fire: String = "gun", // weapons only: gun, rail, missile, flame, melee, none
) {
  fun toJson() = JSONObject().apply {
    put("id", id); put("name", name); put("category", category); put("fire", fire)
    put("shapes", JSONArray().also { a -> shapes.forEach { a.put(it.toJson()) } })
  }

  companion object {
    fun fromJson(o: JSONObject): CustomPartData {
      val arr = o.getJSONArray("shapes")
      return CustomPartData(
          o.getString("id"), o.optString("name", "Custom"), o.getString("category"),
          (0 until arr.length()).mapNotNull { Shape.fromJson(arr.getJSONObject(it)) }, o.optString("fire", "gun"),
      )
    }
  }
}

/** Turns a drawing into game numbers: heavier and more armoured the bigger it is. */
object CustomStats {
  fun derive(d: CustomPartData): Map<String, Float> {
    val vol = d.shapes.sumOf { it.volume().toDouble() }.toFloat()
    val armorSurface = d.shapes.filter { it.layer.painted }.sumOf { it.surface().toDouble() }.toFloat()
    val glow = d.shapes.count { !it.layer.painted && it.layer.id.startsWith("glow") }
    val mass = max(0.1f, vol * 1.8f)
    val armor = armorSurface * 14f
    val extentZ = bounds(d).let { it.second.z - it.first.z }
    val extentY = bounds(d).let { it.second.y - it.first.y }
    val m = LinkedHashMap<String, Float>()
    m["mass"] = mass
    m["armor"] = armor
    when (d.category) {
      "torso" -> { m["power"] = 80f + vol * 40f; m["heatCap"] = 60f + vol * 14f; m["sensor"] = 1f }
      "legs" -> { m["speed"] = (75f - extentY * 8f - mass * 0.6f).coerceIn(20f, 70f); m["capacity"] = 20f + vol * 30f; m["power"] = -8f - mass * 0.4f }
      "arm" -> { m["power"] = -2f - mass; m["aim"] = (1.4f - mass * 0.1f).coerceIn(0.6f, 1.4f) }
      "head" -> { m["sensor"] = 0.8f + glow * 0.15f; m["power"] = -3f - glow }
      "back" -> { m["power"] = -3f + glow * -1f }
      "shoulder" -> { m["power"] = 0f }
      "accessory" -> { m["power"] = -glow.toFloat() }
      "weapon" -> {
        val len = max(0.4f, extentZ)
        val (dmg, rate, heat, range) = when (d.fire) {
          "rail" -> listOf(60f + len * 40f, 0.5f, 30f, 360f)
          "missile" -> listOf(30f + len * 10f, 1.2f, 10f, 240f)
          "plasma" -> listOf(30f + len * 8f, 1.5f, 18f, 180f)
          "scatter" -> listOf(7f + len * 1.5f, 1.8f, 8f, 45f)
          "beam" -> listOf(8f + len * 2f, 10f, 5f, 220f)
          "grenade" -> listOf(28f + len * 6f, 2f, 9f, 110f)
          "mortar" -> listOf(40f + len * 8f, 0.7f, 16f, 320f)
          "arc" -> listOf(18f + len * 3f, 4f, 12f, 40f)
          "flak" -> listOf(26f + len * 6f, 1.4f, 8f, 200f)
          "swarm" -> listOf(9f + len * 2f, 0.35f, 14f, 200f)
          "lance" -> listOf(90f + len * 40f, 0.6f, 30f, 300f)
          "mine" -> listOf(60f + len * 10f, 0.5f, 6f, 40f)
          "flame" -> listOf(8f + len * 2f, 14f, -4f, 35f)
          "melee" -> listOf(40f + len * 15f, 1.4f, 5f, 6f)
          "none" -> listOf(0f, 0f, 0f, 0f)
          else -> listOf(8f + len * 5f, 7f, 3f, 110f)
        }
        m["damage"] = dmg; m["rate"] = rate; m["heat"] = heat; m["range"] = range
        m["power"] = -(4f + dmg * rate * 0.04f)
      }
    }
    return m
  }

  /** Approximate bounding box from shape centres and half sizes. */
  fun bounds(d: CustomPartData): Pair<Vector3, Vector3> {
    if (d.shapes.isEmpty()) return Pair(Vector3(0f), Vector3(0f))
    var lo = Vector3(1e9f, 1e9f, 1e9f); var hi = Vector3(-1e9f, -1e9f, -1e9f)
    for (s in d.shapes) {
      val r = max(s.size.x, max(s.size.y, s.size.z)) / 2f
      lo = Vector3(min(lo.x, s.pos.x - r), min(lo.y, s.pos.y - r), min(lo.z, s.pos.z - r))
      hi = Vector3(max(hi.x, s.pos.x + r), max(hi.y, s.pos.y + r), max(hi.z, s.pos.z + r))
    }
    return Pair(lo, hi)
  }
}

/** Reads and writes custom parts in the app's private storage (files/parts/<id>.json). */
object CustomPartStore {
  private fun dir(ctx: Context) = File(ctx.filesDir, "parts").apply { mkdirs() }

  fun loadAll(ctx: Context): List<CustomPartData> =
      dir(ctx).listFiles { f -> f.extension == "json" }?.sortedBy { it.name }?.mapNotNull {
        runCatching { CustomPartData.fromJson(JSONObject(it.readText())) }.getOrNull()
      } ?: emptyList()

  fun save(ctx: Context, d: CustomPartData) {
    File(dir(ctx), "${d.id}.json").writeText(d.toJson().toString(1))
  }

  fun delete(ctx: Context, id: String) {
    File(dir(ctx), "$id.json").delete()
  }

  /** First run: copy the example parts from assets/starter_parts so the Workshop is not empty. */
  fun seedIfEmpty(ctx: Context) {
    val d = dir(ctx)
    if (d.listFiles { f -> f.extension == "json" }?.isNotEmpty() == true) return
    val names = ctx.assets.list("starter_parts") ?: return
    for (n in names) File(d, n).writeText(ctx.assets.open("starter_parts/$n").bufferedReader().use { it.readText() })
  }

  fun newId(ctx: Context): String = "custom_" + System.currentTimeMillis().toString(36)
}
