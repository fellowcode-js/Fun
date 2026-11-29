package com.mechbuilder.vr

import androidx.core.net.toUri
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.SystemBase
import com.meta.spatial.core.Vector3
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.Visible

private fun modelEntity(asset: String, visible: Boolean = true): Entity =
    Entity.create(
        listOf(
            Mesh("apk:///$asset".toUri(), hittable = MeshCollision.NoCollision),
            Transform(Pose(Vector3(0f, 0f, 0f))),
            Visible(visible),
        ),
    )

/**
 * Draws the two gloved hands on top of the controllers (the SDK's default controller models are
 * hidden in [MechVrActivity]). Hands show the open pose normally and the grip pose while the grip
 * button is held, or while the right hand is holding a tool.
 */
class HandSystem : SystemBase() {
  private class Hand(val open: Entity, val grip: Entity)

  private var leftHand: Hand? = null
  private var rightHand: Hand? = null

  fun createEntities() {
    leftHand = Hand(modelEntity("models/hand_l_open.glb"), modelEntity("models/hand_l_grip.glb", false))
    rightHand = Hand(modelEntity("models/hand_r_open.glb"), modelEntity("models/hand_r_grip.glb", false))
  }

  override fun execute() {
    val l = leftHand ?: return
    val r = rightHand ?: return
    val body = Body.avatar() ?: return
    update(l, Body.read(body, left = true), VrConfig.GRIP_BUTTON_LEFT, forceGrip = false)
    update(r, Body.read(body, left = false), VrConfig.GRIP_BUTTON_RIGHT, forceGrip = Inventory.equipped != null)
  }

  private fun update(hand: Hand, reading: HandReading?, gripMask: Int, forceGrip: Boolean) {
    if (reading == null) {
      hand.open.setComponent(Visible(false))
      hand.grip.setComponent(Visible(false))
      return
    }
    val pose = reading.pose * Pose(Vector3(0f, 0f, 0f), modelFix())
    val gripping = forceGrip || reading.isDown(gripMask)
    hand.open.setComponent(Transform(pose))
    hand.grip.setComponent(Transform(pose))
    hand.open.setComponent(Visible(!gripping))
    hand.grip.setComponent(Visible(gripping))
  }
}

/** Keeps the equipped tool glued to the right hand. */
class ToolSystem : SystemBase() {
  private var toolEntity: Entity? = null

  init {
    Inventory.listeners.add { tool -> onEquippedChanged(tool) }
  }

  private fun onEquippedChanged(tool: ToolDef?) {
    toolEntity?.destroy()
    toolEntity = tool?.let { modelEntity(it.asset, visible = false) }
  }

  override fun execute() {
    val tool = toolEntity ?: return
    val body = Body.avatar() ?: return
    val reading = Body.read(body, left = false)
    if (reading == null) {
      tool.setComponent(Visible(false))
      return
    }
    tool.setComponent(Transform(reading.pose * Pose(Vector3(0f, 0f, 0f), modelFix())))
    tool.setComponent(Visible(true))
  }
}
