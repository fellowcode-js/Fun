package com.mechbuilder.vr

/** Everything the player can pull out of the wheel. Add a row here and a .glb in assets/models. */
data class ToolDef(
    val id: String,
    val displayName: String,
    val asset: String, // path under assets/
    val longestSideMetres: Float, // used to size the icon in the wheel
)

object Tools {
  val HAMMER = ToolDef("hammer", "Build Hammer", "models/tool_hammer.glb", 0.53f)
  val WELDER = ToolDef("welder", "Arc Welder", "models/tool_welder.glb", 0.47f)
  val WRENCH = ToolDef("wrench", "Wrench", "models/tool_wrench.glb", 0.44f)
  val IMPACT_DRIVER = ToolDef("impact_driver", "Impact Driver", "models/tool_impact_driver.glb", 0.36f)
  val PAINT_SPRAYER = ToolDef("paint_sprayer", "Paint Sprayer", "models/tool_paint_sprayer.glb", 0.40f)
  val PLASMA_CUTTER = ToolDef("plasma_cutter", "Plasma Cutter", "models/tool_plasma_cutter.glb", 0.61f)
}

/**
 * The player's inventory. The wheel menu reads [items]; whatever the player picks becomes
 * [equipped] and shows up in the right hand. Other systems (building, welding, ...) can listen with
 * [onEquippedChanged] later.
 */
object Inventory {
  val items: MutableList<ToolDef> =
      mutableListOf(
          Tools.HAMMER,
          Tools.WELDER,
          Tools.WRENCH,
          Tools.IMPACT_DRIVER,
          Tools.PAINT_SPRAYER,
          Tools.PLASMA_CUTTER,
      )

  var equipped: ToolDef? = null
    private set

  val listeners = mutableListOf<(ToolDef?) -> Unit>()

  fun equip(tool: ToolDef?) {
    if (tool == equipped) return
    equipped = tool
    listeners.forEach { it(tool) }
  }
}
