package com.mechbuilder.vr

/**
 * Who needs the laser pointers right now. Panels are clicked with the controllers' rays, which the
 * SDK only draws while the default controller models are shown. Several systems open panels, so each
 * one sets its own flag here and [com.mechbuilder.vr.game.GameSystem] applies the result.
 */
object Pointer {
  @Volatile var bay = false
  @Volatile var menu = false
  @Volatile var lobby = false
  val any get() = bay || menu || lobby
}
