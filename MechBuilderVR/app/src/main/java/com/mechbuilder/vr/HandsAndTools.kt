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
            Transform(Pose(Vector3(0f, -100f, 0f))),
            Visible(visible),
        ),
    )

/**
 * The pilot's gloves, drawn on the controllers (the SDK's own controller models are hidden).
 * Index finger follows the trigger (pointing / resting on it / pulled), the other three follow
 * the grip. Each is a set of pre-posed meshes (modeling/build_glove.py); the curl eases between
 * them over VrConfig.FINGER_CURL_TIME so closing the hand animates instead of popping.
 */
class HandSystem : SystemBase() {
  private class Hand(side: String) {
    val frames = Array(INDEX_LEVELS) { i -> Array(GRIP_LEVELS) { g -> modelEntity("models/glove_${side}_i${i}_g$g.glb", false) } }
    var index = 0f
    var grip = 0f
    var shown: Entity? = null

    fun show(e: Entity?) {
      if (e === shown) return
      // new frame first, then hide the old one, so there is never a frame with no hand
      e?.setComponent(Visible(true))
      shown?.setComponent(Visible(false))
      shown = e
    }
  }

  private var leftHand: Hand? = null
  private var rightHand: Hand? = null
  private var lastNs = 0L

  fun createEntities() {
    leftHand = Hand("l")
    rightHand = Hand("r")
  }

  override fun execute() {
    val l = leftHand ?: return
    val r = rightHand ?: return
    val now = System.nanoTime()
    val dt = if (lastNs == 0L) 0f else ((now - lastNs) / 1e9f).coerceIn(0f, 0.05f)
    lastNs = now
    val body = Body.avatar() ?: return
    update(l, Body.read(body, left = true), dt, VrConfig.GRIP_BUTTON_LEFT, VrConfig.TRIGGER_LEFT, VrConfig.TRIGGER_TOUCH_LEFT, false)
    update(r, Body.read(body, left = false), dt, VrConfig.GRIP_BUTTON_RIGHT, VrConfig.TRIGGER_RIGHT, VrConfig.TRIGGER_TOUCH_RIGHT, Inventory.equipped != null)
  }

  private fun update(hand: Hand, reading: HandReading?, dt: Float, gripMask: Int, trigMask: Int, touchMask: Int, holding: Boolean) {
    if (reading == null) {
      hand.show(null)
      return
    }
    val gripTarget = if (holding || reading.isDown(gripMask)) 1f else 0f
    val indexTarget = when {
      holding || reading.isDown(trigMask) -> 1f
      reading.isDown(touchMask) -> 0.5f
      else -> 0f
    }
    val step = dt / VrConfig.FINGER_CURL_TIME
    hand.grip = approach(hand.grip, gripTarget, step)
    hand.index = approach(hand.index, indexTarget, step)
    val e = hand.frames[level(hand.index, INDEX_LEVELS)][level(hand.grip, GRIP_LEVELS)]
    e.setComponent(Transform(reading.pose * handLocal()))
    hand.show(e)
  }

  private fun approach(v: Float, target: Float, step: Float) =
      if (v < target) minOf(target, v + step) else maxOf(target, v - step)

  private fun level(v: Float, n: Int) = Math.round(v * (n - 1)).coerceIn(0, n - 1)

  companion object {
    const val INDEX_LEVELS = 3
    const val GRIP_LEVELS = 3
  }
}

/** Keeps the equipped tool in the right fist. Tools share the glove's hand frame. */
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
    tool.setComponent(Transform(reading.pose * handLocal()))
    tool.setComponent(Visible(true))
  }
}
