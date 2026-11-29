package com.mechbuilder.vr.mech

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.meta.spatial.core.Vector3
import kotlin.math.abs

/** Which number of the selected shape a nudge button edits. */
enum class Field(val label: String) {
  POS_X("Move X"), POS_Y("Move Y"), POS_Z("Move Z"),
  ROT_X("Tilt"), ROT_Y("Turn"), ROT_Z("Roll"),
  SIZE_X("Width"), SIZE_Y("Height"), SIZE_Z("Length"),
}

/**
 * The part builder's state and editing rules. The panel only calls these functions; the bay system
 * redraws the workbench whenever [version] changes.
 *
 * Parts are authored on the RIGHT side (+X). Left-hand slots mirror them automatically.
 */
object Workshop {
  val CATEGORIES = listOf("torso" to "Cockpit", "legs" to "Legs", "arm" to "Arm", "head" to "Head", "shoulder" to "Shoulder",
      "back" to "Backpack", "weapon" to "Weapon", "accessory" to "Add-on")
  val FIRE_TYPES = listOf("gun", "rail", "missile", "plasma", "scatter", "beam", "grenade", "mortar", "flame", "arc", "flak", "swarm", "lance", "mine", "melee", "none")
  private val NAMES = listOf("Mk I", "Raptor", "Bulwark", "Viper", "Anvil", "Ghost", "Havoc", "Titan", "Spark", "Rook")
  /** Step sizes: metres for move/size, degrees for tilt/turn/roll. */
  val MOVE_STEPS = listOf(0.25f, 0.1f, 0.03f, 0.01f)
  val ANGLE_STEPS = listOf(45f, 15f, 5f, 1f)

  var draft by mutableStateOf<CustomPartData?>(null)
  var selected by mutableIntStateOf(-1)
  var step by mutableIntStateOf(1)
  var symmetry by mutableStateOf(true)
  var version by mutableIntStateOf(0)
  var customs by mutableStateOf(listOf<CustomPartData>())
  var note by mutableStateOf("")
  /** When on, the editor shows the "link to script" settings for the selected shape. */
  var linkMode by mutableStateOf(false)
  private var editingExisting = false

  fun refresh(ctx: Context) { customs = CustomPartStore.loadAll(ctx) }

  /** When on, move / turn / size buttons apply to every shape in the part at once. */
  var allMode by mutableStateOf(false)
  private val undoStack = ArrayDeque<CustomPartData>()
  private val redoStack = ArrayDeque<CustomPartData>()
  var canUndo by mutableStateOf(false)
  var canRedo by mutableStateOf(false)

  private fun changed() { version++ }
  private fun put(d: CustomPartData) {
    draft?.let { prev -> if (prev != d) { undoStack.addLast(prev); if (undoStack.size > 60) undoStack.removeFirst(); redoStack.clear() } }
    draft = d
    canUndo = undoStack.isNotEmpty(); canRedo = false
    changed()
  }

  fun undo() {
    val prev = undoStack.removeLastOrNull() ?: return
    draft?.let { redoStack.addLast(it) }
    draft = prev
    if (selected >= prev.shapes.size) selected = prev.shapes.size - 1
    canUndo = undoStack.isNotEmpty(); canRedo = redoStack.isNotEmpty()
    changed()
  }

  fun redo() {
    val next = redoStack.removeLastOrNull() ?: return
    draft?.let { undoStack.addLast(it) }
    draft = next
    if (selected >= next.shapes.size) selected = next.shapes.size - 1
    canUndo = undoStack.isNotEmpty(); canRedo = redoStack.isNotEmpty()
    changed()
  }

  fun selectStep(dir: Int) {
    val n = draft?.shapes?.size ?: return
    if (n == 0) return
    selected = ((if (selected < 0) 0 else selected + dir) % n + n) % n
    changed()
  }

  /** Copies the selected shape to the other side (mirrored in X), even with symmetry off. */
  fun mirrorCopy() {
    val d = draft ?: return
    val s = d.shapes.getOrNull(selected) ?: return
    val m = s.copy(pos = Vector3(-s.pos.x, s.pos.y, s.pos.z), rot = Vector3(s.rot.x, -s.rot.y, -s.rot.z), pivot = Vector3(-s.pivot.x, s.pivot.y, s.pivot.z))
    selected = d.shapes.size
    put(d.copy(shapes = d.shapes + m))
  }

  /** Rounds the selected shape's position to the current step size. */
  fun snap() {
    val d = draft ?: return
    val s = d.shapes.getOrNull(selected) ?: return
    val st = MOVE_STEPS[step]
    fun r(v: Float) = Math.round(v / st) * st
    put(d.copy(shapes = d.shapes.mapIndexed { i, x -> if (i == selected) x.copy(pos = Vector3(r(s.pos.x), r(s.pos.y), r(s.pos.z))) else x }))
  }

  // ---- starting / finishing -------------------------------------------------------------------

  fun newPart(category: String) {
    undoStack.clear(); redoStack.clear(); canUndo = false; canRedo = false
    editingExisting = false
    selected = -1
    draft = CustomPartData("", "My ${CATEGORIES.first { it.first == category }.second} ${NAMES.random()}", category, emptyList())
    note = ""
    changed()
  }

  fun edit(d: CustomPartData) {
    undoStack.clear(); redoStack.clear(); canUndo = false; canRedo = false
    editingExisting = true
    selected = if (d.shapes.isEmpty()) -1 else 0
    draft = d
    note = ""
    changed()
  }

  fun close() { draft = null; selected = -1; changed() }

  fun cycleName() {
    val d = draft ?: return
    val base = d.name.substringBeforeLast(' ')
    put(d.copy(name = "$base ${NAMES.random()}"))
  }

  fun cycleFire() {
    val d = draft ?: return
    put(d.copy(fire = FIRE_TYPES[(FIRE_TYPES.indexOf(d.fire) + 1) % FIRE_TYPES.size]))
  }

  /** Saves into storage and makes the part available in the bay. Returns false if there is nothing to save. */
  fun save(ctx: Context): Boolean {
    val d = draft ?: return false
    if (d.shapes.isEmpty()) { note = "Add at least one shape."; return false }
    val withId = if (editingExisting && d.id.isNotEmpty()) d else d.copy(id = CustomPartStore.newId(ctx))
    CustomPartStore.save(ctx, withId)
    PartCatalog.reloadCustom(ctx)
    refresh(ctx)
    draft = withId
    editingExisting = true
    note = "Saved. Find it under ${CATEGORIES.first { it.first == withId.category }.second}."
    BayState.geometryVersion++ // parts that use it may have changed
    return true
  }

  fun delete(ctx: Context, id: String) {
    CustomPartStore.delete(ctx, id)
    PartCatalog.reloadCustom(ctx)
    refresh(ctx)
    // empty any slot that used it
    var bp = BayState.blueprint
    bp.parts.filterValues { it == id }.keys.forEach { bp = bp.with(it, null) }
    BayState.replace(bp)
    if (draft?.id == id) close()
  }

  // ---- shapes ---------------------------------------------------------------------------------

  private fun defaultCentre(category: String) = when (category) {
    "torso" -> Vector3(0f, 2.2f, 0f)
    "legs" -> Vector3(0.7f, 1.0f, 0f)
    "arm" -> Vector3(0.1f, -0.6f, 0.1f)
    "weapon" -> Vector3(0f, 0f, 0.6f)
    else -> Vector3(0f, 0.3f, 0f)
  }

  fun addShape(type: ShapeType) {
    val d = draft ?: return
    val s = Shape(type, PaintLayer.PRIMARY, defaultCentre(d.category), Vector3(0f, 0f, 0f), Vector3(0.4f, 0.4f, 0.4f))
    selected = d.shapes.size
    put(d.copy(shapes = d.shapes + s))
  }

  fun select(i: Int) { selected = i; changed() }

  fun delete() {
    val d = draft ?: return
    if (selected !in d.shapes.indices) return
    val twin = twinOf(selected)
    val drop = setOfNotNull(selected, if (symmetry) twin else null)
    selected = -1
    put(d.copy(shapes = d.shapes.filterIndexed { i, _ -> i !in drop }))
  }

  fun duplicate() {
    val d = draft ?: return
    val s = d.shapes.getOrNull(selected) ?: return
    val copy = s.copy(pos = Vector3(s.pos.x, s.pos.y + 0.1f, s.pos.z))
    selected = d.shapes.size
    put(d.copy(shapes = d.shapes + copy))
  }

  fun setLayer(layer: PaintLayer) {
    val d = draft ?: return
    val i = selected
    if (i !in d.shapes.indices) return
    val twin = if (symmetry) twinOf(i) else null
    put(d.copy(shapes = d.shapes.mapIndexed { k, s -> if (k == i || k == twin) s.copy(layer = layer) else s }))
  }

  /** The other half of a mirrored pair, or null. */
  private fun twinOf(i: Int): Int? {
    val d = draft ?: return null
    val a = d.shapes.getOrNull(i) ?: return null
    if (abs(a.pos.x) < 0.005f) return null
    return d.shapes.indices.firstOrNull { j ->
      val b = d.shapes[j]
      j != i && b.type == a.type && b.layer == a.layer && abs(b.pos.x + a.pos.x) < 0.006f &&
          abs(b.pos.y - a.pos.y) < 0.006f && abs(b.pos.z - a.pos.z) < 0.006f && abs(b.size.x - a.size.x) < 0.006f
    }
  }

  // ---- linking shapes to script variables ----------------------------------------------------

  private fun mapSelected(f: (Shape, Boolean) -> Shape) {
    val d = draft ?: return
    val i = selected
    if (i !in d.shapes.indices) return
    val twin = if (symmetry) twinOf(i) else null
    put(d.copy(shapes = d.shapes.mapIndexed { k, s -> if (k == i) f(s, false) else if (k == twin) f(s, true) else s }))
  }

  private fun defaultAmount(a: Act) = when (a) {
    Act.MOVE_X, Act.MOVE_Y, Act.MOVE_Z -> 0.3f
    Act.TURN_X, Act.TURN_Y, Act.TURN_Z -> 45f
    Act.SPIN_X, Act.SPIN_Y, Act.SPIN_Z -> 90f
    Act.GROW -> 0.5f
    else -> 0f
  }

  fun amountStep(a: Act) = when (a) {
    Act.MOVE_X, Act.MOVE_Y, Act.MOVE_Z -> 0.05f
    Act.TURN_X, Act.TURN_Y, Act.TURN_Z -> 5f
    Act.SPIN_X, Act.SPIN_Y, Act.SPIN_Z -> 15f
    else -> 0.1f
  }

  fun amountUnit(a: Act) = when (a) {
    Act.MOVE_X, Act.MOVE_Y, Act.MOVE_Z -> "m per 1.0"
    Act.TURN_X, Act.TURN_Y, Act.TURN_Z -> "° per 1.0"
    Act.SPIN_X, Act.SPIN_Y, Act.SPIN_Z -> "°/s per 1.0"
    Act.GROW -> "× per 1.0"
    else -> ""
  }

  fun setAct(a: Act) = mapSelected { s, _ -> s.copy(act = a, amount = defaultAmount(a)) }

  fun setChannel(name: String) = mapSelected { s, _ -> s.copy(chan = if (name.isBlank()) "" else ControlDef.cleanId(name)) }

  fun nudgeAmount(dir: Int) = mapSelected { s, _ -> s.copy(amount = Math.round((s.amount + dir * amountStep(s.act)) * 100f) / 100f) }

  /** axis 0..2 = x, y, z of the hinge point (relative to the shape's centre), 1 cm per tap. */
  fun nudgePivot(axis: Int, dir: Int) = mapSelected { s, mirrored ->
    val m = if (mirrored && axis == 0) -1f else 1f
    val d = dir * (if (step >= 2) 0.01f else 0.05f)
    fun q(v: Float) = Math.round(v * 1000f) / 1000f
    s.copy(pivot = Vector3(q(s.pivot.x + if (axis == 0) d * m else 0f), q(s.pivot.y + if (axis == 1) d else 0f), q(s.pivot.z + if (axis == 2) d else 0f)))
  }

  fun value(f: Field): Float {
    val s = draft?.shapes?.getOrNull(selected) ?: return 0f
    return when (f) {
      Field.POS_X -> s.pos.x; Field.POS_Y -> s.pos.y; Field.POS_Z -> s.pos.z
      Field.ROT_X -> s.rot.x; Field.ROT_Y -> s.rot.y; Field.ROT_Z -> s.rot.z
      Field.SIZE_X -> s.size.x; Field.SIZE_Y -> s.size.y; Field.SIZE_Z -> s.size.z
    }
  }

  private fun change(s: Shape, f: Field, delta: Float, mirrored: Boolean): Shape {
    val m = if (mirrored) -1f else 1f
    fun q(v: Float) = Math.round(v * 1000f) / 1000f
    return when (f) {
      Field.POS_X -> s.copy(pos = Vector3(q(s.pos.x + delta * m), s.pos.y, s.pos.z))
      Field.POS_Y -> s.copy(pos = Vector3(s.pos.x, q(s.pos.y + delta), s.pos.z))
      Field.POS_Z -> s.copy(pos = Vector3(s.pos.x, s.pos.y, q(s.pos.z + delta)))
      Field.ROT_X -> s.copy(rot = Vector3(s.rot.x + delta, s.rot.y, s.rot.z))
      Field.ROT_Y -> s.copy(rot = Vector3(s.rot.x, s.rot.y + delta * m, s.rot.z))
      Field.ROT_Z -> s.copy(rot = Vector3(s.rot.x, s.rot.y, s.rot.z + delta * m))
      Field.SIZE_X -> s.copy(size = Vector3(q((s.size.x + delta).coerceIn(0.02f, 6f)), s.size.y, s.size.z))
      Field.SIZE_Y -> s.copy(size = Vector3(s.size.x, q((s.size.y + delta).coerceIn(0.02f, 6f)), s.size.z))
      Field.SIZE_Z -> s.copy(size = Vector3(s.size.x, s.size.y, q((s.size.z + delta).coerceIn(0.02f, 6f))))
    }
  }

  /** dir is +1 or -1. Keeps a mirrored twin in step, creates one when a centred shape is moved off-centre, and merges them back at x = 0. */
  fun nudge(f: Field, dir: Int) {
    val d = draft ?: return
    if (allMode) {
      // the whole part: positions move together; turns spin every shape about the part's centre; sizes scale everything
      val delta = dir * (if (f.name.startsWith("ROT")) ANGLE_STEPS[step] else MOVE_STEPS[step])
      val out = d.shapes.map { s ->
        when (f) {
          Field.POS_X, Field.POS_Y, Field.POS_Z -> change(s, f, delta, false)
          Field.SIZE_X, Field.SIZE_Y, Field.SIZE_Z -> {
            val k = 1f + delta
            val axis = f.ordinal - Field.SIZE_X.ordinal
            val p = s.pos; val z = s.size
            s.copy(pos = Vector3(if (axis == 0) p.x * k else p.x, if (axis == 1) p.y * k else p.y, if (axis == 2) p.z * k else p.z),
                size = Vector3(if (axis == 0) (z.x * k).coerceIn(0.02f, 6f) else z.x, if (axis == 1) (z.y * k).coerceIn(0.02f, 6f) else z.y, if (axis == 2) (z.z * k).coerceIn(0.02f, 6f) else z.z))
          }
          Field.ROT_Y -> {
            val a = Math.toRadians(delta.toDouble()); val c = Math.cos(a).toFloat(); val sn = Math.sin(a).toFloat()
            s.copy(pos = Vector3(s.pos.x * c + s.pos.z * sn, s.pos.y, -s.pos.x * sn + s.pos.z * c), rot = Vector3(s.rot.x, s.rot.y + delta, s.rot.z))
          }
          else -> change(s, f, delta, false)
        }
      }
      put(d.copy(shapes = out))
      return
    }
    val i = selected
    val s = d.shapes.getOrNull(i) ?: return
    val delta = dir * (if (f.name.startsWith("ROT")) ANGLE_STEPS[step] else MOVE_STEPS[step])
    val twin = if (symmetry) twinOf(i) else null
    val shapes = d.shapes.toMutableList()
    val moved = change(s, f, delta, false)
    shapes[i] = moved
    if (twin != null) shapes[twin] = change(shapes[twin], f, delta, true)
    var out: List<Shape> = shapes
    if (symmetry && f == Field.POS_X) {
      val hadTwin = twin != null
      if (hadTwin && abs(moved.pos.x) < 0.005f) {
        // the pair met in the middle: merge into one centred shape
        out = shapes.filterIndexed { k, _ -> k != twin }.toMutableList().also {
          val idx = if (twin!! < i) i - 1 else i
          it[idx] = it[idx].copy(pos = Vector3(0f, moved.pos.y, moved.pos.z))
          selected = idx
        }
      } else if (!hadTwin && abs(s.pos.x) < 0.005f && abs(moved.pos.x) >= 0.005f) {
        out = shapes + moved.copy(pos = Vector3(-moved.pos.x, moved.pos.y, moved.pos.z), rot = Vector3(moved.rot.x, -moved.rot.y, -moved.rot.z))
      }
    }
    put(d.copy(shapes = out))
  }
}
