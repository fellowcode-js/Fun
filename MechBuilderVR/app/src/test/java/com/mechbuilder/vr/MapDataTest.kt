package com.mechbuilder.vr

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Both playable maps ship complete data: terrain, heights, layout, minimap, and every prop the layout uses. */
class MapDataTest {
  private val assets = File("src/main/assets")

  private fun check(map: String, minimap: String) {
    assertTrue("$map terrain", File(assets, "map/${map}_terrain.glb").exists())
    assertTrue("$map minimap", File(assets, minimap).exists())
    val hj = JSONObject(File(assets, "map/${map}_height.json").readText())
    val n = hj.getInt("n")
    assertEquals("$map height grid", n * n, hj.getJSONArray("h").length())
    val layout = JSONObject(File(assets, "map/${map}_layout.json").readText())
    val half = hj.getDouble("size") / 2
    val inst = layout.getJSONArray("instances")
    for (i in 0 until inst.length()) {
      val o = inst.getJSONObject(i)
      assertTrue("$map prop ${o.getString("t")}", File(assets, "map/${o.getString("t")}.glb").exists())
      assertTrue("$map prop inside the map", Math.abs(o.getDouble("x")) < half && Math.abs(o.getDouble("z")) < half)
    }
    val spawns = layout.getJSONArray("spawns")
    var far = 0
    for (i in 0 until spawns.length()) if (spawns.getJSONObject(i).optBoolean("far", false)) far++
    assertTrue("$map needs at least 12 PvP pads, has $far", far >= 12)
    assertTrue("$map needs inner pads for Survival", spawns.length() - far >= 6)
    assertTrue("$map pickups", layout.getJSONArray("pickups").length() >= 12)
    val cols = layout.getJSONArray("colliders")
    for (i in 0 until cols.length()) assertEquals(4, cols.getJSONArray(i).length())
    val kinds = (0 until layout.getJSONArray("pickups").length()).map { layout.getJSONArray("pickups").getJSONObject(it).getString("kind") }.toSet()
    assertEquals(setOf("repair", "coolant", "shield"), kinds)
    assertTrue(layout.getDouble("playRadius") < half)
  }

  @Test fun desert() = check("desert", "map/minimap.jpg")
  @Test fun frost() = check("frost", "map/minimap_frost.jpg")
}
