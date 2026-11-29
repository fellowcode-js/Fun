package com.mechbuilder.vr.game

import android.graphics.Color
import androidx.core.net.toUri
import com.mechbuilder.vr.aimDown
import com.mechbuilder.vr.add
import com.mechbuilder.vr.dot
import com.mechbuilder.vr.len
import com.mechbuilder.vr.lerpTo
import com.mechbuilder.vr.mulf
import com.mechbuilder.vr.modelFix
import com.mechbuilder.vr.sub
import com.mechbuilder.vr.yawFacing
import com.mechbuilder.vr.mech.PaintScheme
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.SceneMaterial
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.SceneObjectSystem
import com.meta.spatial.toolkit.Transform
import kotlin.math.sqrt

/**
 * Another player, drawn from their head and hand positions: a pilot's helmet (no face, just a visor),
 * suit, harness and life-support pack, with arms that bend to reach the hands.
 *
 * The body hangs from the head: neck below it, torso that turns to face the way the head looks, hips
 * lower down, legs scaled so the boots meet the ground. Arms use a two-bone solve (shoulder, elbow,
 * wrist) with the elbow pushed down and back.
 */
class PilotAvatar(private val sceneObjects: () -> SceneObjectSystem) {
  private fun model(path: String): Entity =
      Entity.create(listOf(Mesh("apk:///$path".toUri(), hittable = MeshCollision.NoCollision), Transform(Pose(Vector3(0f, -100f, 0f)))))

  private val helmet = model("pilot/pilot_helmet.glb")
  private val torso = model("pilot/pilot_torso.glb")
  private val legs = model("pilot/pilot_legs.glb")
  private val upperL = model("pilot/pilot_arm_upper.glb")
  private val lowerL = model("pilot/pilot_arm_lower.glb")
  private val upperR = model("pilot/pilot_arm_upper.glb")
  private val lowerR = model("pilot/pilot_arm_lower.glb")
  private val handL = model("models/hand_l_open.glb")
  private val handR = model("models/hand_r_open.glb")
  private val all = listOf(helmet, torso, legs, upperL, lowerL, upperR, lowerR, handL, handR)
  private var bodyYaw = Quaternion(0f, 0f, 0f)
  private var fx = 0f
  private var fz = 1f

  private companion object {
    const val UPPER = 0.30f
    const val LOWER = 0.28f
    const val NECK_DROP = 0.20f // eyes to the base of the neck
    const val TORSO_LEN = 0.56f // neck base to hips
    const val LEG_LEN = 0.92f // hips to the soles, as modelled
  }

  /** Paints the suit and helmet from a mech's paint scheme so a squad reads as a team. */
  fun setColors(p: PaintScheme) {
    fun dark(c: Int) = Color.argb(255, (Color.red(c) * 0.62f).toInt(), (Color.green(c) * 0.62f).toInt(), (Color.blue(c) * 0.62f).toInt())
    for (e in all) {
      sceneObjects().getSceneObject(e)?.thenAccept { so ->
        val mesh = so.mesh ?: return@thenAccept
        fun set(name: String, c: Int) { runCatching { (mesh.getMaterial(name) as? SceneMaterial)?.setAlbedoColor(Color.valueOf(c)) } }
        set("helmet_main", p.primary)
        set("helmet_trim", p.accent)
        set("suit_main", p.secondary)
        set("suit_trim", dark(p.secondary))
      }
    }
  }

  /**
   * [head] and the hands are world poses. A null hand means that controller is not tracked: the arm hangs.
   * [groundY] is the height of the ground under the player.
   */
  fun update(head: Pose, left: Pose?, right: Pose?, groundY: Float) {
    helmet.setComponent(Transform(head))

    // the body turns with the head, but not when looking straight up or down
    val look = head.q * Vector3.Forward
    val flat = sqrt(look.x * look.x + look.z * look.z)
    if (flat > 0.3f) {
      fx = look.x / flat
      fz = look.z / flat
      bodyYaw = yawFacing(fx, fz)
    }
    val neck = head.t.add(Vector3(0f, -NECK_DROP, 0f)).sub(Vector3(fx * 0.03f, 0f, fz * 0.03f))
    torso.setComponent(Transform(Pose(neck, bodyYaw)))

    val hips = neck.add(Vector3(0f, -TORSO_LEN, 0f))
    val legScale = ((hips.y - groundY) / LEG_LEN).coerceIn(0.4f, 1.35f)
    legs.setComponent(Transform(Pose(hips, bodyYaw)))
    legs.setComponent(Scale(Vector3(1f, legScale, 1f)))

    arm(neck, -1f, left, upperL, lowerL, handL, "l")
    arm(neck, 1f, right, upperR, lowerR, handR, "r")
    shadow.follow(Pose(Vector3(hips.x, groundY, hips.z), bodyYaw))
  }

  private val shadow = com.mechbuilder.vr.fx.BlobShadow(0.42f)

  private fun arm(neck: Vector3, side: Float, hand: Pose?, upper: Entity, lower: Entity, handModel: Entity, tag: String) {
    val shoulder = neck.add(bodyYaw * Vector3(side * 0.21f, -0.07f, 0f))
    val rightV = Vector3(fz, 0f, -fx) // left-handed: right = up x forward
    val target = hand?.t ?: shoulder.add(Vector3(0f, -(UPPER + LOWER) * 0.92f, 0f)).add(Vector3(fx * 0.08f, 0f, fz * 0.08f))

    // two-bone solve
    val d = target.sub(shoulder)
    val reach = UPPER + LOWER - 0.005f
    val dist = d.len().coerceIn(0.08f, reach)
    val dir = if (d.len() < 1e-4f) Vector3(0f, -1f, 0f) else d.mulf(1f / d.len())
    val a = (UPPER * UPPER - LOWER * LOWER + dist * dist) / (2f * dist)
    val h = sqrt((UPPER * UPPER - a * a).coerceAtLeast(0f))
    // elbow points down, a little outward and back; remove the part along the arm direction
    var pole = Vector3(0f, -1f, 0f).add(rightV.mulf(side * 0.45f)).sub(Vector3(fx * 0.35f, 0f, fz * 0.35f))
    pole = pole.sub(dir.mulf(pole.dot(dir)))
    val pl = pole.len()
    pole = if (pl < 1e-4f) rightV.mulf(side) else pole.mulf(1f / pl)
    val elbow = shoulder.add(dir.mulf(a)).add(pole.mulf(h))
    val wrist = shoulder.add(dir.mulf(dist))

    upper.setComponent(Transform(Pose(shoulder, aimDown(elbow.sub(shoulder)))))
    lower.setComponent(Transform(Pose(elbow, aimDown(wrist.sub(elbow)))))
    if (hand != null) handModel.setComponent(Transform(hand * Pose(Vector3(0f, 0f, 0f), modelFix())))
    else handModel.setComponent(Transform(Pose(Vector3(0f, -100f, 0f))))
  }

  fun destroy() {
    all.forEach { it.destroy() }
    shadow.destroy()
  }
}
