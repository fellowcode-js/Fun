package com.mechbuilder.vr

import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class HandGeometryTest {
  private val level = Pose(Vector3(0f, 1f, 0f), Quaternion(0f, 0f, 0f))

  @Test fun fingertipIsAheadOfTheController() {
    val tip = fingertip(level, left = false)
    assertTrue("tip ahead of the ring: $tip", tip.z > 0.02f)
    assertTrue("tip within reach of the ring: $tip", tip.z < 0.12f && kotlin.math.abs(tip.y - 1f) < 0.08f)
  }

  @Test fun palmIsBehindAndBelowTheRing() {
    val p = palm(level, left = false)
    assertTrue("palm behind the ring: $p", p.z < -0.02f)
    assertTrue("palm below the ring: $p", p.y < 1f)
  }

  @Test fun handsMirror() {
    val r = fingertip(level, left = false)
    val l = fingertip(level, left = true)
    assertEquals(-r.x, l.x, 1e-4f)
    assertEquals(r.z, l.z, 1e-4f)
  }

  @Test fun fingertipFollowsControllerYaw() {
    val turned = Pose(Vector3(0f, 1f, 0f), Quaternion(0f, 90f, 0f))
    val tip = fingertip(turned, left = false)
    assertTrue("turned 90 degrees, the tip points along +x: $tip", tip.x > 0.02f && kotlin.math.abs(tip.z) < 0.05f)
  }

  @Test fun rigMotionCarriesPoses() {
    RigMotion.reset()
    RigMotion.moved(Pose(Vector3(1f, 0f, 0f)))
    RigMotion.moved(Pose(Vector3(0f, 0f, 2f)))
    val p = RigMotion.apply(Pose(Vector3(0f, 1f, 0f)))
    assertEquals(1f, p.t.x, 1e-5f); assertEquals(1f, p.t.y, 1e-5f); assertEquals(2f, p.t.z, 1e-5f)
    RigMotion.reset()
    assertEquals(0f, RigMotion.apply(Pose(Vector3(0f, 0f, 0f))).t.x, 0f)
  }

  @Test fun seatedRemapKeepsHandFixedToTheMech() {
    val before = Pose(Vector3(5f, 0f, 5f), Quaternion(0f, 10f, 0f))
    val after = Pose(Vector3(5.2f, 0f, 5.1f), Quaternion(0f, 14f, 0f))
    val handWorld = before * Pose(Vector3(0.2f, 2.5f, 0.6f))
    RigMotion.reset()
    RigMotion.moved(after * before.inverse())
    val moved = RigMotion.apply(handWorld)
    val local = after.inverse() * moved
    assertEquals(0.2f, local.t.x, 1e-4f); assertEquals(2.5f, local.t.y, 1e-4f); assertEquals(0.6f, local.t.z, 1e-4f)
    RigMotion.reset()
  }
}
