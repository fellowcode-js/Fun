package com.mechbuilder.vr

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Checks that every part in parts.json has a valid model and the sockets / muzzles the game relies on. */
class PartsIntegrityTest {
  private val assets = File("src/main/assets")
  private val parts = JSONObject(File(assets, "parts/parts.json").readText()).getJSONArray("parts")

  private fun glbJson(f: File): JSONObject {
    val b = ByteBuffer.wrap(f.readBytes()).order(ByteOrder.LITTLE_ENDIAN)
    assertEquals("glTF magic in ${f.name}", 0x46546C67, b.int)
    b.int; b.int
    val len = b.int
    assertEquals("JSON chunk in ${f.name}", 0x4E4F534A, b.int)
    val bytes = ByteArray(len); b.get(bytes)
    return JSONObject(String(bytes))
  }

  @Test fun everyPartHasAValidModel() {
    assertEquals(65, parts.length())
    for (i in 0 until parts.length()) {
      val p = parts.getJSONObject(i)
      val f = File(assets, p.getString("model"))
      assertTrue("model missing: ${f.path}", f.exists())
      val j = glbJson(f)
      assertTrue("${p.getString("id")} has no meshes", j.getJSONArray("meshes").length() > 0)
      // the root must be the facing wrapper the game's orientation fix expects
      val nodes = j.getJSONArray("nodes")
      val scene = j.getJSONArray("scenes").getJSONObject(0).getJSONArray("nodes")
      assertEquals(1, scene.length())
      assertEquals("__sdk_facing", nodes.getJSONObject(scene.getInt(0)).getString("name"))
    }
  }

  @Test fun socketsAndMuzzlesExist() {
    for (i in 0 until parts.length()) {
      val p = parts.getJSONObject(i)
      val id = p.getString("id")
      val cat = p.getString("category")
      val names = (0 until p.getJSONArray("sockets").length()).map { p.getJSONArray("sockets").getJSONObject(it).getString("name") }.toSet()
      when (cat) {
        "torso" -> for (s in listOf("head", "arm_l", "arm_r", "shoulder_l", "shoulder_r", "back", "acc_roof", "acc_brow_l", "acc_brow_r", "acc_back_l", "acc_back_r"))
          assertTrue("$id missing socket $s", s in names)
        "legs" -> assertTrue("$id missing hip", "hip" in names)
        "arm" -> assertTrue("$id missing hand", "hand" in names)
      }
      val meta = p.getJSONObject("meta")
      val fire = meta.optString("fire", "none")
      val damage = p.getJSONObject("stats").optDouble("damage", 0.0)
      if (fire != "none" && damage > 0) {
        val hasMuzzle = meta.has("muzzle") || (meta.has("muzzleL") && meta.has("muzzleR"))
        assertTrue("$id fires '$fire' but has no muzzle", hasMuzzle)
      }
    }
  }

  @Test fun partsStayWithinSaneBounds() {
    for (i in 0 until parts.length()) {
      val p = parts.getJSONObject(i)
      val j = glbJson(File(assets, p.getString("model")))
      val acc = j.getJSONArray("accessors")
      for (m in 0 until j.getJSONArray("meshes").length()) {
        val prims = j.getJSONArray("meshes").getJSONObject(m).getJSONArray("primitives")
        for (k in 0 until prims.length()) {
          val a = acc.getJSONObject(prims.getJSONObject(k).getJSONObject("attributes").getInt("POSITION"))
          val mn = a.getJSONArray("min"); val mx = a.getJSONArray("max")
          for (axis in 0..2) {
            assertTrue("${p.getString("id")} extends beyond 8 m", mn.getDouble(axis) > -8.0 && mx.getDouble(axis) < 8.0)
          }
        }
      }
    }
  }
}
