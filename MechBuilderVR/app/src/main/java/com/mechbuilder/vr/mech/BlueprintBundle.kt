package com.mechbuilder.vr.mech

import org.json.JSONArray
import org.json.JSONObject

/** A blueprint plus the custom parts it uses, so another player's game can draw it. */
object BlueprintBundle {
  fun toJson(bp: MechBlueprint): JSONObject {
    val customs = JSONArray()
    val forges = JSONArray()
    for (id in bp.parts.values.distinct()) {
      PartCatalog[id]?.custom?.let { customs.put(it.toJson()) }
      PartCatalog[id]?.forge?.let { forges.put(it.toJson()) }
    }
    return JSONObject().put("bp", bp.toJson()).put("customs", customs).put("forges", forges)
  }

  /** Null if the data is damaged. Parts that cannot be found are dropped from the result. */
  fun fromJson(o: JSONObject): MechBlueprint? = runCatching {
    o.optJSONArray("customs")?.let { a ->
      for (i in 0 until minOf(a.length(), 24)) PartCatalog.addRemote(CustomPartData.fromJson(a.getJSONObject(i)))
    }
    o.optJSONArray("forges")?.let { a ->
      for (i in 0 until minOf(a.length(), 8)) PartCatalog.addRemoteForge(WeaponDesign.fromJson(a.getJSONObject(i)))
    }
    MechBlueprint.fromJson(o.getJSONObject("bp"))
  }.getOrNull()
}
