package com.mechbuilder.vr.mech

import android.content.Context
import com.meta.spatial.core.Vector3
import com.mechbuilder.vr.VrConfig
import kotlin.math.max
import org.json.JSONArray
import org.json.JSONObject

/**
 * A place in the blueprint that holds one part. [category] is which parts fit, [socket] is the name of
 * the socket on the parent it plugs into, [left] marks mirrored left-hand slots.
 */
enum class Slot(val category: String, val label: String, val left: Boolean = false, val group: String = "Core") {
  TORSO("torso", "Cockpit"),
  LEGS("legs", "Legs"),
  HEAD("head", "Head"),
  BACK("back", "Backpack"),
  ARM_L("arm", "Left Arm", true, "Arms"),
  ARM_R("arm", "Right Arm", false, "Arms"),
  WEAPON_L("weapon", "Left Weapon", true, "Arms"),
  WEAPON_R("weapon", "Right Weapon", false, "Arms"),
  SHOULDER_L("shoulder", "Left Shoulder", true, "Arms"),
  SHOULDER_R("shoulder", "Right Shoulder", false, "Arms"),
  ACC_ROOF("accessory", "Roof Mount", false, "Add-ons"),
  ACC_BROW_L("accessory", "Left Brow", true, "Add-ons"),
  ACC_BROW_R("accessory", "Right Brow", false, "Add-ons"),
  ACC_BACK_L("accessory", "Left Rear", true, "Add-ons"),
  ACC_BACK_R("accessory", "Right Rear", false, "Add-ons");

  /** The twin slot on the other side, if there is one. */
  fun mirror(): Slot? = when (this) {
    ARM_L -> ARM_R; ARM_R -> ARM_L; WEAPON_L -> WEAPON_R; WEAPON_R -> WEAPON_L
    SHOULDER_L -> SHOULDER_R; SHOULDER_R -> SHOULDER_L
    ACC_BROW_L -> ACC_BROW_R; ACC_BROW_R -> ACC_BROW_L; ACC_BACK_L -> ACC_BACK_R; ACC_BACK_R -> ACC_BACK_L
    else -> null
  }
  /** Slots that may be left empty. */
  val optional get() = this != TORSO && this != LEGS
}

class SocketDef(val name: String, val pos: Vector3, val accepts: List<String>, val label: String)

class PartDef(
    val id: String,
    val name: String,
    val category: String,
    val desc: String,
    val model: String, // path under assets/
    val sockets: Map<String, SocketDef>,
    val stats: Map<String, Float>,
    val meta: JSONObject,
    val custom: CustomPartData? = null,
    val forge: WeaponDesign? = null,
) {
  val isCustom get() = custom != null || forge != null
  fun stat(key: String, default: Float = 0f) = stats[key] ?: default
  fun socket(name: String): SocketDef? = sockets[name]
}

/** Everything the bay can offer. Loaded once from assets/parts/parts.json (written by the Python modeling scripts). */
object PartCatalog {
  private val byId = LinkedHashMap<String, PartDef>()
  /** Custom parts that arrived over the network with another player's mech. Kept out of the bay's lists. */
  private val remote = HashMap<String, PartDef>()
  val all: Collection<PartDef> get() = byId.values

  fun load(context: Context) {
    if (byId.isNotEmpty()) return
    val text = context.assets.open("parts/parts.json").bufferedReader().use { it.readText() }
    val arr = JSONObject(text).getJSONArray("parts")
    // built-ins first, the player's own after
    for (i in 0 until arr.length()) {
      val o = arr.getJSONObject(i)
      val sockets = LinkedHashMap<String, SocketDef>()
      val sa = o.getJSONArray("sockets")
      for (k in 0 until sa.length()) {
        val s = sa.getJSONObject(k)
        val p = s.getJSONArray("pos")
        val acc = s.getJSONArray("accepts")
        sockets[s.getString("name")] =
            SocketDef(
                s.getString("name"),
                Vector3(p.getDouble(0).toFloat(), p.getDouble(1).toFloat(), p.getDouble(2).toFloat()),
                List(acc.length()) { acc.getString(it) },
                s.optString("label", s.getString("name")),
            )
      }
      val stats = LinkedHashMap<String, Float>()
      val so = o.getJSONObject("stats")
      for (key in so.keys()) stats[key] = so.getDouble(key).toFloat()
      val part =
          PartDef(
              o.getString("id"), o.getString("name"), o.getString("category"), o.optString("desc"),
              "parts/" + o.getString("id") + ".glb", sockets, stats, o.optJSONObject("meta") ?: JSONObject(),
          )
      byId[part.id] = part
    }
    CustomPartStore.seedIfEmpty(context)
    reloadCustom(context)
  }

  operator fun get(id: String?): PartDef? = id?.let { byId[it] ?: remote[it] }

  /** Registers a part from another player so their mech can be drawn here. Capped so a bad client cannot flood us. */
  fun addRemote(d: CustomPartData) {
    if (remote.size > 200) return
    val safe = d.copy(shapes = d.shapes.take(300))
    remote[safe.id] = fromCustom(safe)
  }

  fun forSlot(slot: Slot): List<PartDef> = all.filter { it.category == slot.category }

  /** Re-reads the player's own parts. Call after saving or deleting one. */
  fun reloadCustom(context: Context) {
    byId.entries.removeAll { it.value.isCustom }
    CustomPartStore.loadAll(context).forEach { d -> byId[d.id] = fromCustom(d) }
    ForgeStore.loadAll(context).forEach { d -> byId[d.id] = Forge.toPart(d) }
  }

  /** A forged weapon from another player. */
  fun addRemoteForge(d: WeaponDesign) {
    if (remote.size > 200) return
    remote[d.id] = Forge.toPart(d)
  }

  /** Gives a drawing sockets and metadata by borrowing the layout of a built-in part of the same kind. */
  fun fromCustom(d: CustomPartData): PartDef {
    val sockets = LinkedHashMap<String, SocketDef>()
    val meta = JSONObject()
    val z = VrConfig.GLTF_Z_SIGN
    fun sock(name: String, p: Vector3, accepts: String) { sockets[name] = SocketDef(name, Vector3(p.x, p.y, p.z * z), listOf(accepts), name) }
    val (lo, hi) = CustomStats.bounds(d)
    when (d.category) {
      "torso" -> byId["torso_frame"]?.let { base ->
        sockets.putAll(base.sockets)
        base.meta.keys().forEach { meta.put(it, base.meta.get(it)) }
      }
      "legs" -> sock("hip", Vector3(0f, max(1.2f, hi.y), 0f), "torso").also {
        meta.put("height", max(1.2f, hi.y).toDouble())
      }
      "arm" -> sock("hand", Vector3(0f, lo.y + 0.1f, hi.z), "weapon")
      "weapon" -> {
        meta.put("fire", d.fire)
        meta.put("muzzle", JSONArray(listOf(0.0, 0.0, hi.z.toDouble() * z)))
      }
    }
    return PartDef(d.id, d.name, d.category, "Your design (${d.shapes.size} shapes).", "", sockets, CustomStats.derive(d), meta, d)
  }
}
