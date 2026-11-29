package com.mechbuilder.vr.mech

import android.graphics.Color
import androidx.core.net.toUri
import com.mechbuilder.vr.VrConfig
import com.meta.spatial.core.Entity
import com.meta.spatial.core.Pose
import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import com.meta.spatial.runtime.SceneMaterial
import com.meta.spatial.runtime.SceneObject
import com.meta.spatial.toolkit.Mesh
import com.meta.spatial.toolkit.MeshCollision
import com.meta.spatial.toolkit.Scale
import com.meta.spatial.toolkit.SceneObjectSystem
import com.meta.spatial.toolkit.Transform
import com.meta.spatial.toolkit.TransformParent
import com.meta.spatial.toolkit.Visible

private operator fun Vector3.plus(o: Vector3) = Vector3(x + o.x, y + o.y, z + o.z)
private fun Vector3.mul(s: PartScale) = Vector3(x * s.x, y * s.y, z * s.z)

/** Where one shape sits relative to its parent entity. */
class Placement(val pos: Vector3, val rot: Quaternion, val size: Vector3)

/** Spawns entities for custom shapes and recolours any entity by material name. Shared by the mech and the workbench. */
class ShapeSpawner(private val sceneObjects: () -> SceneObjectSystem) {
  var paint = PaintScheme()

  fun placement(shape: Shape, offset: Vector3, mirror: Boolean, scale: PartScale, k: Float = 1f): Placement {
    val mx = if (mirror) -1f else 1f
    val pos = Vector3(shape.pos.x * mx * scale.x * k, shape.pos.y * scale.y * k, shape.pos.z * scale.z * k) + offset
    val rot = Quaternion(shape.rot.x, shape.rot.y * mx, shape.rot.z * mx)
    val size = Vector3(shape.size.x * scale.x * k, shape.size.y * scale.y * k, shape.size.z * scale.z * k)
    return Placement(pos, rot, size)
  }

  fun spawn(root: Entity, shape: Shape, offset: Vector3, mirror: Boolean, scale: PartScale, k: Float = 1f): Entity {
    val pl = placement(shape, offset, mirror, scale, k)
    val e = Entity.create(
        listOf(
            Mesh("apk:///prims/${shape.type.id}_${shape.layer.id}.glb".toUri(), hittable = MeshCollision.NoCollision),
            Transform(Pose(pl.pos, pl.rot)),
            Scale(pl.size),
            TransformParent(root),
        ),
    )
    repaintWhenReady(e)
    return e
  }

  fun repaintWhenReady(e: Entity) {
    // the mesh loads asynchronously; getSceneObject completes once it exists
    sceneObjects().getSceneObject(e)?.thenAccept { so -> applyPaint(so) }
  }

  private fun applyPaint(so: SceneObject) {
    val mesh = so.mesh ?: return
    fun set(name: String, color: Int) {
      runCatching { (mesh.getMaterial(name) as? SceneMaterial)?.setAlbedoColor(Color.valueOf(color)) }
    }
    set("paint_primary", paint.primary)
    set("paint_secondary", paint.secondary)
    set("paint_accent", paint.accent)
  }
}

/** A custom shape that is linked to a script variable, plus what it needs to be moved each frame. */
private class Anim(
    val entity: Entity,
    val shape: Shape,
    val mirror: Boolean,
    val base: Placement,
    var spin: Float = 0f, // accumulated degrees for the Spin actions
    var lastShown: Boolean = true,
)

/** Where a weapon's barrels are, in the mech's own space. */
class Muzzle(val pos: Vector3, val fire: String, val partId: String)

/**
 * Turns a [MechBlueprint] into entities: one root at the mech's feet, one child per part (or per
 * shape, for custom parts) placed on the socket it plugs into. Rebuilding is cheap, so every bay
 * change just calls [build] again.
 *
 * Built-in part geometry lives in glTF space (front = -Z) and is converted by [c]. Custom shapes are
 * authored directly in Spatial SDK space (front = +Z), so they skip [c].
 * Every part's size sliders scale its mesh and the sockets it offers to its children.
 */
class MechAssembler(private val sceneObjects: () -> SceneObjectSystem) {
  var root: Entity? = null
    private set
  private val children = mutableListOf<Entity>()
  private val anims = mutableListOf<Anim>()
  private val spawner = ShapeSpawner(sceneObjects)
  var seatLocal = Vector3(0f, 3f, 0f) // eye point inside the cockpit, relative to the root
    private set
  var height = 4f
    private set

  private var shadow: com.mechbuilder.vr.fx.BlobShadow? = null
  private var cockpitShell: Entity? = null
  /** Only the local pilot's mech gets a cockpit interior; it is shown while they sit in it. */
  var withCockpit = false
  var cockpitVisible = false
    set(v) { field = v; cockpitShell?.setComponent(Visible(v)) }
  private var lastPose: Pose? = null

  /** Weapon barrels per slot (mech space). A slot can have several, e.g. twin mortars. */
  val muzzles = HashMap<Slot, List<Muzzle>>()

  /** Every variable name that custom shapes are linked to. The logic editor lists these. */
  val channelsUsed: Set<String> get() = anims.map { it.shape.chan }.toSet()

  private fun c(v: Vector3) = Vector3(v.x, v.y, v.z * VrConfig.GLTF_Z_SIGN)

  fun build(bp: MechBlueprint, pose: Pose) {
    destroy()
    spawner.paint = bp.paint
    val r = Entity.create(listOf(Transform(pose)))
    root = r

    /** Places one part. [origin] is in glTF space. */
    fun put(part: PartDef, slot: Slot, origin: Vector3) {
      val sc = bp.scale(slot)
      val custom = part.custom
      val forged = part.forge
      if (forged != null) {
        // a Weapon Malyu design: one model per module, laid out on the frame's attachment points
        for ((model, off) in Forge.layout(forged)) {
          val e = Entity.create(
              listOf(
                  Mesh("apk:///$model".toUri(), hittable = MeshCollision.NoCollision),
                  Transform(Pose(c(origin + off.mul(sc)), Quaternion(0f, 0f, 0f))),
                  Scale(Vector3(sc.x, sc.y, sc.z)),
                  TransformParent(r),
              ),
          )
          children += e
          spawner.repaintWhenReady(e)
        }
      } else if (custom != null) {
        custom.shapes.forEach { sh ->
          val e = spawner.spawn(r, sh, c(origin), slot.left, sc)
          children += e
          if (sh.animated) anims += Anim(e, sh, slot.left, spawner.placement(sh, c(origin), slot.left, sc))
        }
      } else {
        val e = Entity.create(
            listOf(
                Mesh("apk:///${part.model}".toUri(), hittable = MeshCollision.NoCollision),
                Transform(Pose(c(origin), Quaternion(0f, 0f, 0f))),
                Scale(Vector3(sc.x, sc.y, sc.z)),
                TransformParent(r),
            ),
        )
        children += e
        spawner.repaintWhenReady(e)
      }
      recordMuzzles(part, slot, origin, sc)
    }

    val legs = bp.part(Slot.LEGS)
    val torso = bp.part(Slot.TORSO)
    val legScale = bp.scale(Slot.LEGS)
    val hip = (legs?.socket("hip")?.pos ?: Vector3(0f, 2.3f, 0f)).mul(legScale)
    if (legs != null) put(legs, Slot.LEGS, Vector3(0f, 0f, 0f))
    if (torso == null) return
    put(torso, Slot.TORSO, hip)
    val ts = bp.scale(Slot.TORSO)
    fun at(socket: String): Vector3? = torso.socket(socket)?.pos?.mul(ts)?.let { hip + it }

    for (side in listOf("l", "r")) {
      val armSlot = if (side == "l") Slot.ARM_L else Slot.ARM_R
      val arm = bp.part(armSlot)
      val armPos = at("arm_$side")
      if (arm != null && armPos != null) {
        put(arm, armSlot, armPos)
        val wSlot = if (side == "l") Slot.WEAPON_L else Slot.WEAPON_R
        val weapon = bp.part(wSlot)
        val hand = arm.socket("hand")?.pos?.mul(bp.scale(armSlot))
        if (weapon != null && hand != null) put(weapon, wSlot, armPos + hand)
      }
      val shSlot = if (side == "l") Slot.SHOULDER_L else Slot.SHOULDER_R
      bp.part(shSlot)?.let { sh -> at("shoulder_$side")?.let { put(sh, shSlot, it) } }
    }
    bp.part(Slot.BACK)?.let { b -> at("back")?.let { put(b, Slot.BACK, it) } }
    bp.part(Slot.HEAD)?.let { h -> at("head")?.let { put(h, Slot.HEAD, it) } }
    for (slot in Slot.values()) {
      if (slot.category != "accessory") continue
      val acc = bp.part(slot) ?: continue
      at(slot.name.lowercase())?.let { put(acc, slot, it) }
    }

    // where the pilot's eyes go, from the torso's own metadata
    val seat = torso.meta.optJSONArray("seat")
    if (seat != null) {
      seatLocal = c(hip + Vector3(seat.getDouble(0).toFloat(), seat.getDouble(1).toFloat(), seat.getDouble(2).toFloat()).mul(ts))
    }
    height = hip.y + torso.meta.optDouble("height", 1.7).toFloat() * ts.y

    if (withCockpit) {
      cockpitShell = Entity.create(
          listOf(
              Mesh("apk:///fx/cockpit_interior.glb".toUri(), hittable = MeshCollision.NoCollision),
              Transform(Pose(seatLocal, Quaternion(0f, 0f, 0f))),
              TransformParent(r),
              Visible(cockpitVisible),
          ),
      )
      children += cockpitShell!!
      spawner.repaintWhenReady(cockpitShell!!)
    }

    // contact shadow sized to the stance: wide legs and tracks get a bigger one
    val stance = when (bp.parts[Slot.LEGS]) { "legs_tracks", "legs_quad" -> 2.6f; "legs_heavy", "legs_hover" -> 2.2f; else -> 1.8f } * legScale.x
    shadow = com.mechbuilder.vr.fx.BlobShadow(stance).also { it.follow(pose) }
    lastPose = pose
  }

  /** Reads "muzzle", or "muzzleL"/"muzzleR", from a part's metadata. The offsets are glTF space, like part origins. */
  private fun recordMuzzles(part: PartDef, slot: Slot, origin: Vector3, sc: PartScale) {
    val fire = part.meta.optString("fire", "")
    if (fire.isEmpty() || fire == "none") return
    // a part with no damage of its own (a decorative shoulder) has nothing to fire
    if (part.stat("damage") <= 0f) return
    val list = ArrayList<Muzzle>()
    for (key in listOf("muzzle", "muzzleL", "muzzleR")) {
      val a = part.meta.optJSONArray(key) ?: continue
      if (a.length() < 3) continue
      val m = Vector3(a.getDouble(0).toFloat(), a.getDouble(1).toFloat(), a.getDouble(2).toFloat()).mul(sc)
      // left-hand parts are mirrored in x
      val mm = if (slot.left) Vector3(-m.x, m.y, m.z) else m
      list += Muzzle(c(origin + mm), fire, part.id)
    }
    if (list.isNotEmpty()) muzzles[slot] = list
  }

  fun setPose(pose: Pose) {
    root?.setComponent(Transform(pose))
    shadow?.follow(pose)
    lastPose = pose
  }

  /**
   * Moves every shape that is linked to a script variable. [value] reads a variable (0 if unknown).
   * Cheap when nothing is linked.
   */
  fun animate(value: (String) -> Float, dt: Float) {
    for (a in anims) {
      val v = value(a.shape.chan)
      val s = a.shape
      val amt = s.amount
      val mx = if (a.mirror) -1f else 1f
      var pos = a.base.pos
      var rot = a.base.rot
      var size = a.base.size
      var visible = true
      when (s.act) {
        Act.MOVE_X -> pos = pos + Vector3(v * amt * mx, 0f, 0f)
        Act.MOVE_Y -> pos = pos + Vector3(0f, v * amt, 0f)
        Act.MOVE_Z -> pos = pos + Vector3(0f, 0f, v * amt)
        Act.TURN_X, Act.TURN_Y, Act.TURN_Z, Act.SPIN_X, Act.SPIN_Y, Act.SPIN_Z -> {
          val spinning = s.act == Act.SPIN_X || s.act == Act.SPIN_Y || s.act == Act.SPIN_Z
          if (spinning) a.spin = (a.spin + v * amt * dt) % 360f
          val deg = if (spinning) a.spin else v * amt
          val axis = when (s.act) { Act.TURN_X, Act.SPIN_X -> 0; Act.TURN_Y, Act.SPIN_Y -> 1; else -> 2 }
          val sign = if (axis == 0) 1f else mx // yaw and roll flip on the mirrored side
          val q = when (axis) { 0 -> Quaternion(deg, 0f, 0f); 1 -> Quaternion(0f, deg * sign, 0f); else -> Quaternion(0f, 0f, deg * sign) }
          // swing about the hinge point: rotate the offset from the hinge, then put it back
          val pv = Vector3(s.pivot.x * mx, s.pivot.y, s.pivot.z)
          val rotatedPivot = q * pv
          pos = pos + Vector3(pv.x - rotatedPivot.x, pv.y - rotatedPivot.y, pv.z - rotatedPivot.z)
          rot = q * rot
        }
        Act.GROW -> { val k = (1f + v * amt).coerceAtLeast(0.02f); size = Vector3(size.x * k, size.y * k, size.z * k) }
        Act.SHOW -> visible = v >= 0.5f
        Act.HIDE -> visible = v < 0.5f
        Act.NONE -> {}
      }
      a.entity.setComponent(Transform(Pose(pos, rot)))
      a.entity.setComponent(Scale(size))
      if (visible != a.lastShown) { a.lastShown = visible; a.entity.setComponent(Visible(visible)) }
    }
  }

  fun destroy() {
    children.forEach { it.destroy() }
    children.clear()
    anims.clear()
    muzzles.clear()
    root?.destroy()
    root = null
    shadow?.destroy()
    shadow = null
    cockpitShell = null
  }

  /** Recolour without rebuilding (used while picking a colour). */
  fun repaint(p: PaintScheme) {
    spawner.paint = p
    children.forEach { spawner.repaintWhenReady(it) }
  }
}
