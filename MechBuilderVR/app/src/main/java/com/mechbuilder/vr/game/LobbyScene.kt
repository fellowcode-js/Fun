package com.mechbuilder.vr.game

import androidx.core.net.toUri
import com.mechbuilder.vr.R
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Material
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.createPanelEntity

/** Where things stand in the hangar. Spatial SDK space: +Z is toward the big open doorway. */
object LobbyLayout {
  val START = Vector3(0f, 0f, -13.2f) // where you appear; you face the terminal at -Z
  const val START_YAW = 180f
  val MECH_PAD = Vector3(0f, 0.28f, 8f) // top of the central garage pad
  val BENCH = Vector3(8f, 0f, -4f) // the Workshop's bench
  val TERMINAL = Vector3(0f, 0f, -15.5f)
  val BOARD = Vector3(0f, 6.9f, -19.45f)
  /** minX, maxX, minZ, maxZ the player may walk in */
  val WALK_BOX = floatArrayOf(-12.5f, 12.5f, -18.4f, 19f)

  // The terminal model is authored with its screen at glTF z = +0.099, facing -Z; SDK space flips Z.
  const val TERMINAL_SCREEN_Y = 1.30f
  const val TERMINAL_SCREEN_Z = -0.099f
  const val TERMINAL_W = 1.16f
  const val TERMINAL_H = 0.66f
  const val BOARD_W = 3.1f
  const val BOARD_H = 1.7f
  const val MENU_W = 1.7f
  const val MENU_H = 0.95f
}

/** The hangar: shell, computer terminal with a live screen, and the roster board on the back wall. */
class LobbyScene {
  private val entities = ArrayList<Entity>()

  fun build() {
    destroy()
    entities += Entity.create(
        listOf(
            Mesh("mesh://skybox".toUri(), hittable = MeshCollision.NoCollision),
            Material().apply { baseTextureAndroidResourceId = R.drawable.skydome_desert; unlit = true },
            Transform(Pose(Vector3(0f, 0f, 0f))),
        ),
    )
    // the hangar comes in sections, each with its own baked texture (lamp light + ambient occlusion)
    for (section in SECTIONS) {
      entities += Entity.create(listOf(Mesh("apk:///lobby/$section.glb".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(Vector3(0f, 0f, 0f)))))
    }
    com.mechbuilder.vr.combat.Obstacles.set(COLLIDERS.map { floatArrayOf(it[0], it[1], it[2], 20f) })
    entities += Entity.create(listOf(Mesh("apk:///lobby/lobby_terminal.glb".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(LobbyLayout.TERMINAL))))
    entities += Entity.create(listOf(Mesh("apk:///lobby/lobby_board.glb".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(LobbyLayout.BOARD))))

    // viewers stand on the +Z side of both screens and look toward -Z
    val towardWall = Quaternion.lookRotationAroundY(Vector3(0f, 0f, -1f))
    val t = LobbyLayout.TERMINAL
    entities += Entity.createPanelEntity(
        R.id.terminal_panel,
        Transform(Pose(Vector3(t.x, LobbyLayout.TERMINAL_SCREEN_Y, t.z + LobbyLayout.TERMINAL_SCREEN_Z + 0.035f), towardWall)),
    )
    val b = LobbyLayout.BOARD
    entities += Entity.createPanelEntity(R.id.roster_panel, Transform(Pose(Vector3(b.x, b.y, b.z + 0.03f), towardWall)))
  }

  fun destroy() {
    entities.forEach { it.destroy() }
    entities.clear()
  }

  companion object {
    val SECTIONS = listOf("hangar_floor", "hangar_pad", "hangar_walls", "hangar_roof", "hangar_gantry", "hangar_props", "hangar_spares")

    /** Solid things in the hangar (x, z, radius), Spatial SDK space. Matches modeling/build_hangar.py. */
    private val COLLIDERS = listOf(
        floatArrayOf(-8.6f, 8f, 2.0f), floatArrayOf(8.6f, 8f, 2.0f),             // service gantries
        floatArrayOf(12.2f, 5.0f, 1.2f), floatArrayOf(12.2f, 7.0f, 1.2f),         // generator
        floatArrayOf(12.6f, -9.0f, 0.95f), floatArrayOf(12.6f, -11.2f, 0.95f),    // fuel tanks
        floatArrayOf(-12.4f, 13.3f, 0.9f), floatArrayOf(-12.4f, 12f, 0.9f), floatArrayOf(-12.4f, 10.7f, 0.9f), // racks
        floatArrayOf(-12.4f, 5.3f, 0.9f), floatArrayOf(-12.4f, 4f, 0.9f), floatArrayOf(-12.4f, 2.7f, 0.9f),
        floatArrayOf(12f, 14f, 1.1f), floatArrayOf(-11.6f, -10.5f, 1.2f), floatArrayOf(-11.4f, -12.7f, 0.9f), // crates
        floatArrayOf(11.2f, -3f, 0.7f),                                            // tool cart
        floatArrayOf(-12f, 17.8f, 1.0f), floatArrayOf(12.1f, 17.4f, 1.0f),         // barrels
        floatArrayOf(-12f, -3f, 1.3f),                                             // spare legs
        floatArrayOf(12.2f, -15f, 0.7f), floatArrayOf(12.3f, -6.4f, 0.7f), floatArrayOf(12.2f, 10.5f, 0.7f), floatArrayOf(-12.4f, -15.5f, 0.7f),
        floatArrayOf(-13f, -14.5f, 0.7f), floatArrayOf(-13f, -16.2f, 0.7f), floatArrayOf(-13f, -17.8f, 0.7f), // stairs
        floatArrayOf(0f, -15.6f, 0.85f),                                           // terminal desk
    )
  }
}
