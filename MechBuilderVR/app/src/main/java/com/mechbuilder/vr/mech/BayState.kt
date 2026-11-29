package com.mechbuilder.vr.mech

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** What the bay panel is currently showing. Compose state, so the UI redraws when it changes. */
object BayState {
  enum class Page { SLOT, PAINT, SAVES, WORKSHOP, FORGE, CONTROLS, LOGIC }

  var blueprint by mutableStateOf(MechBlueprint())
  var page by mutableStateOf(Page.SLOT)
  var slot by mutableStateOf(Slot.TORSO)
  /** When on, changing a left part or its size changes the matching right one too. */
  var mirror by mutableStateOf(true)
  var toast by mutableStateOf("")
  var savedNames by mutableStateOf(listOf<String>())

  /** Bumped whenever geometry has to be rebuilt; the bay system watches it. */
  var geometryVersion by mutableIntStateOf(0)
  var paintVersion by mutableIntStateOf(0)
  /** Bumped when the script (or anything it depends on) changes; the brain restarts. */
  var logicVersion by mutableIntStateOf(0)
  /** Bumped when the control list or a control's placement changes; the cockpit is redrawn. */
  var controlsVersion by mutableIntStateOf(0)
  /** True during a match: the bay only opens from inside the cockpit and only shows the cockpit tabs. */
  var matchMode by mutableStateOf(false)
  /** The control being edited on the Controls page. */
  var selectedControl by mutableStateOf("")
  /** True while the player is sitting in the cockpit: the panel then shows only the cockpit tabs. */
  var inCockpit by mutableStateOf(false)
  /** When on, grabbing a control with the grip moves it instead of using it. */
  var moveControls by mutableStateOf(false)

  /** Set by the panel buttons, consumed by [MechBaySystem]. */
  @Volatile var wantsCockpit = false
  @Volatile var wantsExit = false
  @Volatile var wantsPanel = false
  @Volatile var wantsSave: Int = -1
  @Volatile var wantsLoad: Int = -1

  fun open(slot: Slot) { this.slot = slot; page = Page.SLOT }

  fun pick(slot: Slot, partId: String?) {
    var bp = blueprint.with(slot, partId)
    val twin = slot.mirror()
    if (mirror && twin != null) {
      bp = bp.with(twin, partId)
      bp = bp.withScale(twin, bp.scale(slot))
    }
    blueprint = bp
    geometryVersion++
  }

  /** Changes one axis of a part's size (axis 0 = width, 1 = height, 2 = length). */
  fun nudgeScale(slot: Slot, axis: Int, delta: Float) {
    val s = blueprint.scale(slot)
    fun f(v: Float) = (Math.round((v + delta) * 100f) / 100f).coerceIn(PartScale.MIN, PartScale.MAX)
    val n = when (axis) { 0 -> s.copy(x = f(s.x)); 1 -> s.copy(y = f(s.y)); else -> s.copy(z = f(s.z)) }
    var bp = blueprint.withScale(slot, n)
    val twin = slot.mirror()
    if (mirror && twin != null) bp = bp.withScale(twin, n)
    blueprint = bp
    geometryVersion++
  }

  fun resetScale(slot: Slot) {
    var bp = blueprint.withScale(slot, PartScale())
    slot.mirror()?.let { if (mirror) bp = bp.withScale(it, PartScale()) }
    blueprint = bp
    geometryVersion++
  }

  fun setPaint(p: PaintScheme) {
    blueprint = blueprint.copy(paint = p)
    paintVersion++
  }

  fun replace(bp: MechBlueprint) {
    blueprint = bp
    geometryVersion++
    logicChanged()
  }

  // ---- controls and script -------------------------------------------------------------------

  private fun scriptChanged() {
    logicVersion++
    BrainNames.check(blueprint)
  }

  private fun logicChanged() {
    controlsVersion++
    scriptChanged()
  }

  fun setScript(text: String) {
    blueprint = blueprint.copy(script = text)
    scriptChanged()
  }

  fun appendToScript(snippet: String) {
    val cur = blueprint.script.trimEnd()
    setScript(if (cur.isEmpty()) snippet.trim() + "\n" else cur + "\n\n" + snippet.trim() + "\n")
  }

  fun addControl(type: ControlType) {
    val c = ControlDefaults.place(type, blueprint.controls)
    blueprint = blueprint.withControl(c)
    selectedControl = c.id
    logicChanged()
  }

  fun updateControl(c: ControlDef) {
    blueprint = blueprint.withControl(c)
    logicChanged()
  }

  /** Renames a control. The script keeps using the old name until the player edits it, so the editor warns. */
  fun renameControl(oldId: String, newRaw: String) {
    val c = blueprint.control(oldId) ?: return
    val id = ControlDef.cleanId(newRaw)
    if (id == oldId || blueprint.control(id) != null) return
    blueprint = blueprint.withoutControl(oldId).withControl(c.copy(id = id))
    selectedControl = id
    logicChanged()
  }

  fun deleteControl(id: String) {
    blueprint = blueprint.withoutControl(id)
    if (selectedControl == id) selectedControl = ""
    logicChanged()
  }

  fun nudgeControl(id: String, dx: Float, dy: Float, dz: Float, dPitch: Float = 0f, dYaw: Float = 0f) {
    val c = blueprint.control(id) ?: return
    fun q(v: Float) = Math.round(v * 1000f) / 1000f
    updateControl(c.copy(
        pos = com.meta.spatial.core.Vector3(q(c.pos.x + dx), q(c.pos.y + dy), q(c.pos.z + dz)),
        rot = com.meta.spatial.core.Vector3(c.rot.x + dPitch, c.rot.y + dYaw, c.rot.z),
    ))
  }
}
