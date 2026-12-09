package com.mechbuilder.vr.qa

import com.meta.spatial.core.ComponentBase
import com.meta.spatial.core.Entity
import com.meta.spatial.core.GlobalLastUpdate
import io.mockk.clearMocks
import io.mockk.every
import io.mockk.mockk
import io.mockk.mockkObject
import io.mockk.unmockkObject

/**
 * Stands in for the Spatial SDK's native entity layer so game code that spawns effects, bullets and mech parts can
 * run on the JVM. Entities are mocks that remember their components; [live] counts the ones not yet destroyed, which
 * is how the QA bot spots leaked effects.
 */
object FakeEcs {
  class Fake(val comps: MutableMap<Class<*>, ComponentBase> = HashMap(), var destroyed: Boolean = false) { var mock: Entity? = null }

  private val all = ArrayList<Fake>()
  val live get() = all.count { !it.destroyed }
  val created get() = all.size
  /** Component writes to entities that were already destroyed (a use-after-free in the real engine). */
  var writesAfterDestroy = 0

  fun install() {
    all.clear(); extra.clear(); writesAfterDestroy = 0
    mockkObject(Entity.Companion)
    mockkObject(GlobalLastUpdate)
    var tick = 1UL
    every { GlobalLastUpdate.incAndGet() } answers { tick++ }
    every { GlobalLastUpdate.get() } answers { tick }
    fun make(cs: List<ComponentBase>): Entity {
      val f = Fake(); cs.forEach { f.comps[it.javaClass] = it }
      all += f
      val e = mockk<Entity>(relaxed = true)
      f.mock = e
      every { e.setComponent(any()) } answers { val c = firstArg<ComponentBase>(); if (f.destroyed) writesAfterDestroy++; f.comps[c.javaClass] = c; e }
      every { e.setComponents(any<List<ComponentBase>>()) } answers { firstArg<List<ComponentBase>>().forEach { c -> if (f.destroyed) writesAfterDestroy++; f.comps[c.javaClass] = c }; e }
      every { e.destroy() } answers { f.destroyed = true }
      every { e.willBeDeleted() } answers { f.destroyed }
      return e
    }
    every { Entity.create() } answers { make(emptyList()) }
    every { Entity.create(any<ComponentBase>()) } answers { make(listOf(firstArg())) }
    every { Entity.create(any<List<ComponentBase>>()) } answers { make(firstArg()) }
  }

  private val extra = ArrayList<Any>()
  /** Registers any other mock whose call history should be dropped regularly. */
  fun track(m: Any) { extra += m }

  /** mockk remembers every call (with a stack trace) for verification; pooled effect entities are called thousands of times, so forget them. */
  fun forget() {
    val it = all.iterator()
    while (it.hasNext()) {
      val f = it.next()
      val m = f.mock ?: continue
      clearMocks(m, answers = false, recordedCalls = true, childMocks = false)
      if (f.destroyed) f.mock = null
    }
    clearMocks(Entity.Companion, GlobalLastUpdate, answers = false, recordedCalls = true, childMocks = false)
    for (m in extra) clearMocks(m, answers = false, recordedCalls = true, childMocks = true)
  }

  fun uninstall() { unmockkObject(Entity.Companion); unmockkObject(GlobalLastUpdate) }
}
