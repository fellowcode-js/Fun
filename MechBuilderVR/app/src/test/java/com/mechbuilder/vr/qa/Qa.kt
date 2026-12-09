package com.mechbuilder.vr.qa

import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/**
 * What the QA bot found. Findings are de-duplicated by key. Severity: 3 = crash or corrupt state, 2 = wrong behaviour,
 * 1 = rough edge. Coverage records which content the bot actually exercised.
 */
object Qa {
  class Finding(val key: String, val sev: Int, val cat: String, val msg: String, var count: Int = 1, var repro: String = "")

  val findings = LinkedHashMap<String, Finding>()
  private val cov = LinkedHashMap<String, MutableSet<String>>()
  private val expected = LinkedHashMap<String, Int>()
  val metrics = LinkedHashMap<String, Double>()
  val log = ArrayList<String>()
  val rows = ArrayList<JSONObject>()
  fun row(o: JSONObject) { rows += o }

  fun reset() { rows.clear(); findings.clear(); cov.clear(); expected.clear(); metrics.clear(); log.clear() }

  fun report(cat: String, sev: Int, key: String, msg: String, repro: String = "") {
    val f = findings[key]
    if (f != null) { f.count++; return }
    findings[key] = Finding(key, sev, cat, msg, 1, repro)
    println("QA-FINDING sev=$sev [$cat] $key: $msg ${if (repro.isNotEmpty()) "($repro)" else ""}")
  }

  fun crash(cat: String, key: String, t: Throwable, repro: String = "") {
    val where = t.stackTrace.firstOrNull { it.className.startsWith("com.mechbuilder") }?.let { "${it.className.substringAfterLast('.')}.${it.methodName}:${it.lineNumber}" } ?: "?"
    report(cat, 3, "$key@$where", "${t.javaClass.simpleName}: ${t.message}", repro)
  }

  fun cover(group: String, item: String) { cov.getOrPut(group) { LinkedHashSet() } += item }
  fun expect(group: String, total: Int) { expected[group] = total }
  fun covered(group: String) = cov[group]?.size ?: 0
  fun covSet(group: String): Set<String> = cov[group] ?: emptySet()
  fun coverage(group: String): Double = expected[group]?.let { if (it == 0) 1.0 else covered(group).toDouble() / it } ?: 1.0
  fun metric(name: String, v: Double) { metrics[name] = v }

  fun toJson(): JSONObject = JSONObject().apply {
    put("findings", JSONArray().also { a -> findings.values.sortedByDescending { it.sev }.forEach { f ->
      a.put(JSONObject().put("key", f.key).put("sev", f.sev).put("cat", f.cat).put("msg", f.msg).put("count", f.count).put("repro", f.repro)) } })
    put("coverage", JSONObject().also { o -> (expected.keys + cov.keys).forEach { g -> val n = expected[g] ?: covered(g); o.put(g, JSONObject().put("covered", covered(g)).put("of", n).put("items", JSONArray(covSet(g).toList()))) } })
    put("rows", JSONArray().also { a -> rows.forEach { a.put(it) } })
    put("metrics", JSONObject().also { o -> metrics.forEach { (k, v) -> o.put(k, v) } })
  }

  fun write(name: String) {
    val dir = File("build/qa"); dir.mkdirs()
    File(dir, name).writeText(toJson().toString(2))
  }
}
