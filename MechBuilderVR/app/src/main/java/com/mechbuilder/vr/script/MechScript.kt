package com.mechbuilder.vr.script

import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sign
import kotlin.math.sin
import kotlin.math.cos
import kotlin.math.sqrt
import kotlin.math.tan

/*
 * MechScript: the small language players use to program their mech.
 *
 * This file has NO Android or Spatial SDK imports on purpose, so it can be unit tested on a plain JVM
 * (see app/src/test/.../MechScriptTest.kt) and the interpreter can be reasoned about on its own.
 *
 *   // comments start with // or #
 *   on press fire_btn { fire(LEFT) }               // control events: press, release, change
 *   on change throttle { engine = throttle * 100 }
 *   every 0.5 { if heat > 80 { warn = 1 } }         // timers: every 2, every 250ms
 *   always { wing = approach(wing, flaps, 2) }      // runs every frame
 *   when heat > 90 { say("overheating") }          // runs once each time the condition turns true
 *   on start { door = 0 }                           // runs when the mech boots
 *   after 0.3 { fire(RIGHT) }                       // one-shot delay, usable inside any block
 *   def volley(n) { repeat n { fire(LEFT) } }       // your own functions
 *   let x = 5      x += 1      if a { } else { }    repeat 3 { }
 *
 * Any variable you assign is a "channel" that parts and lamps can be linked to.
 */

class ScriptError(val line: Int, message: String) : RuntimeException(message) {
  override fun toString() = "line $line: $message"
}

/** What the game gives scripts: read-only sensors/constants and extra functions such as fire(). */
interface ScriptHost {
  /** Host functions and how many arguments each takes, e.g. "fire" to 1..1. */
  val functions: Map<String, IntRange>

  /** A read-only sensor or constant (hp, heat, LEFT ...). Null when the name is not one. */
  fun read(name: String): Any?

  fun call(name: String, args: List<Any>): Any?
  fun log(text: String)
}

/** The names the editor knows about, used only for the static check (warnings, not errors). */
class ScriptNames(
    val inputs: Set<String>,
    val readOnly: Set<String>,
    val functions: Map<String, IntRange>,
)

// ======================================================================================= tokens

private enum class T { NUM, STR, ID, SYM, EOF }

private class Token(val t: T, val text: String, val num: Double, val line: Int) {
  fun describe() = when (t) { T.EOF -> "the end"; T.STR -> "\"$text\""; else -> "'$text'" }
}

private val TWO_CHAR = setOf("==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "&&", "||")

private fun lex(src: String): List<Token> {
  val out = ArrayList<Token>()
  var i = 0
  var line = 1
  val n = src.length
  while (i < n) {
    val c = src[i]
    when {
      c == '\n' -> { line++; i++ }
      c.isWhitespace() -> i++
      (c == '/' && i + 1 < n && src[i + 1] == '/') || c == '#' -> { while (i < n && src[i] != '\n') i++ }
      c.isDigit() || (c == '.' && i + 1 < n && src[i + 1].isDigit()) -> {
        val s = i
        while (i < n && (src[i].isDigit() || src[i] == '.')) i++
        val txt = src.substring(s, i)
        val v = txt.toDoubleOrNull() ?: throw ScriptError(line, "'$txt' is not a number")
        out += Token(T.NUM, txt, v, line)
      }
      c.isLetter() || c == '_' -> {
        val s = i
        while (i < n && (src[i].isLetterOrDigit() || src[i] == '_' || src[i] == '.')) i++
        out += Token(T.ID, src.substring(s, i), 0.0, line)
      }
      c == '"' -> {
        i++
        val sb = StringBuilder()
        while (i < n && src[i] != '"' && src[i] != '\n') { sb.append(src[i]); i++ }
        if (i >= n || src[i] != '"') throw ScriptError(line, "this text is missing its closing quote")
        i++
        out += Token(T.STR, sb.toString(), 0.0, line)
      }
      else -> {
        val two = if (i + 1 < n) src.substring(i, i + 2) else ""
        if (two in TWO_CHAR) { out += Token(T.SYM, two, 0.0, line); i += 2 }
        else if (c in "+-*/%<>=!(){},;") { out += Token(T.SYM, c.toString(), 0.0, line); i++ }
        else throw ScriptError(line, "I don't understand the character '$c'")
      }
    }
  }
  out += Token(T.EOF, "", 0.0, line)
  return out
}

// ======================================================================================= syntax tree

sealed class Expr { abstract val line: Int }
class Num(val v: Double, override val line: Int) : Expr()
class Str(val v: String, override val line: Int) : Expr()
class Ref(val name: String, override val line: Int) : Expr()
class Unary(val op: String, val e: Expr, override val line: Int) : Expr()
class Bin(val op: String, val l: Expr, val r: Expr, override val line: Int) : Expr()
class Call(val name: String, val args: List<Expr>, override val line: Int) : Expr()

sealed class Stmt { abstract val line: Int }
class Let(val name: String, val e: Expr, override val line: Int) : Stmt()
class Assign(val name: String, val op: String, val e: Expr, override val line: Int) : Stmt()
class If(val cond: Expr, val then: List<Stmt>, val otherwise: List<Stmt>, override val line: Int) : Stmt()
class Repeat(val count: Expr, val body: List<Stmt>, override val line: Int) : Stmt()
class After(val delay: Expr, val millis: Boolean, val body: List<Stmt>, override val line: Int) : Stmt()
class CallStmt(val call: Call, override val line: Int) : Stmt()
class Return(val e: Expr?, override val line: Int) : Stmt()

enum class Kind { START, PRESS, RELEASE, CHANGE, EVERY, ALWAYS, WHEN }
class Handler(val kind: Kind, val name: String, val expr: Expr?, val millis: Boolean, val body: List<Stmt>, val line: Int)
class Def(val name: String, val params: List<String>, val body: List<Stmt>, val line: Int)
class Program(val handlers: List<Handler>, val defs: Map<String, Def>, val topLevel: List<Stmt>)

private val KEYWORDS = setOf(
    "on", "every", "always", "when", "def", "let", "if", "else", "repeat", "after", "return", "and", "or", "not",
    "true", "false",
)

// ======================================================================================= parser

private class Parser(private val toks: List<Token>) {
  private var p = 0
  private fun peek() = toks[p]
  private fun next() = toks[p++]
  private fun isSym(s: String) = peek().t == T.SYM && peek().text == s
  private fun isId(s: String) = peek().t == T.ID && peek().text == s
  private fun err(msg: String, tok: Token = peek()) = ScriptError(tok.line, msg)

  private fun expectSym(s: String) {
    if (!isSym(s)) throw err("expected '$s' but found ${peek().describe()}")
    p++
  }

  private fun identifier(what: String): Token {
    val t = peek()
    if (t.t != T.ID || t.text in KEYWORDS) throw err("expected $what but found ${t.describe()}")
    p++
    return t
  }

  fun parseProgram(): Program {
    val handlers = ArrayList<Handler>()
    val defs = LinkedHashMap<String, Def>()
    val top = ArrayList<Stmt>()
    while (peek().t != T.EOF) {
      if (isSym(";")) { p++; continue }
      val t = peek()
      when {
        isId("on") -> handlers += parseOn()
        isId("every") -> {
          p++
          val e = parseExpr()
          val ms = parseUnit()
          handlers += Handler(Kind.EVERY, "", e, ms, parseBlock(), t.line)
        }
        isId("always") -> { p++; handlers += Handler(Kind.ALWAYS, "", null, false, parseBlock(), t.line) }
        isId("when") -> { p++; val c = parseExpr(); handlers += Handler(Kind.WHEN, "", c, false, parseBlock(), t.line) }
        isId("def") -> {
          p++
          val name = identifier("a function name")
          expectSym("(")
          val params = ArrayList<String>()
          while (!isSym(")")) {
            params += identifier("a parameter name").text
            if (isSym(",")) p++ else break
          }
          expectSym(")")
          if (defs.containsKey(name.text)) throw err("'${name.text}' is defined twice", name)
          defs[name.text] = Def(name.text, params, parseBlock(), t.line)
        }
        else -> top += parseStmt()
      }
    }
    return Program(handlers, defs, top)
  }

  /** Optional "s" or "ms" after a time. Returns true for milliseconds. */
  private fun parseUnit(): Boolean {
    if (isId("ms")) { p++; return true }
    if (isId("s")) { p++ }
    return false
  }

  private fun parseOn(): Handler {
    val on = next()
    val what = peek()
    if (what.t != T.ID) throw err("after 'on' write press, release, change or start")
    p++
    return when (what.text) {
      "start" -> Handler(Kind.START, "", null, false, parseBlock(), on.line)
      "press", "release", "change" -> {
        val name = identifier("the name of a control")
        val kind = when (what.text) { "press" -> Kind.PRESS; "release" -> Kind.RELEASE; else -> Kind.CHANGE }
        Handler(kind, name.text, null, false, parseBlock(), on.line)
      }
      else -> throw err("'on ${what.text}' is not something I know. Use press, release, change or start", what)
    }
  }

  private fun parseBlock(): List<Stmt> {
    expectSym("{")
    val out = ArrayList<Stmt>()
    while (!isSym("}")) {
      if (peek().t == T.EOF) throw err("this block is missing its closing '}'")
      if (isSym(";")) { p++; continue }
      out += parseStmt()
    }
    p++
    return out
  }

  private fun parseStmt(): Stmt {
    val t = peek()
    if (t.t != T.ID) throw err("a statement can't start with ${t.describe()}")
    when (t.text) {
      "let" -> {
        p++
        val name = identifier("a name")
        expectSym("=")
        return Let(name.text, parseExpr(), t.line)
      }
      "if" -> return parseIf()
      "repeat" -> { p++; val n = parseExpr(); return Repeat(n, parseBlock(), t.line) }
      "after" -> {
        p++
        val d = parseExpr()
        val ms = parseUnit()
        return After(d, ms, parseBlock(), t.line)
      }
      "return" -> {
        p++
        val v = if (isSym("}") || isSym(";") || peek().t == T.EOF) null else parseExpr()
        return Return(v, t.line)
      }
      "on", "every", "always", "when", "def" -> throw err("'${t.text}' has to be at the top level, not inside another block")
      "else" -> throw err("'else' without an 'if'")
    }
    if (t.text in KEYWORDS) throw err("'${t.text}' can't start a statement here")
    p++
    val after = peek()
    if (after.t == T.SYM && after.text in setOf("=", "+=", "-=", "*=", "/=")) {
      p++
      return Assign(t.text, after.text, parseExpr(), t.line)
    }
    if (isSym("(")) {
      p--
      val e = parsePrimary()
      return CallStmt(e as Call, t.line)
    }
    throw err("expected '=' or '(' after '${t.text}' but found ${after.describe()}", after)
  }

  private fun parseIf(): Stmt {
    val t = next()
    val cond = parseExpr()
    val then = parseBlock()
    var other: List<Stmt> = emptyList()
    if (isId("else")) {
      p++
      other = if (isId("if")) listOf(parseIf()) else parseBlock()
    }
    return If(cond, then, other, t.line)
  }

  // ---- expressions -----------------------------------------------------------------------------
  fun parseExpr(): Expr = parseOr()

  private fun parseOr(): Expr {
    var l = parseAnd()
    while (isId("or") || isSym("||")) { val t = next(); l = Bin("or", l, parseAnd(), t.line) }
    return l
  }

  private fun parseAnd(): Expr {
    var l = parseNot()
    while (isId("and") || isSym("&&")) { val t = next(); l = Bin("and", l, parseNot(), t.line) }
    return l
  }

  private fun parseNot(): Expr {
    if (isId("not") || isSym("!")) { val t = next(); return Unary("!", parseNot(), t.line) }
    return parseCompare()
  }

  private fun parseCompare(): Expr {
    var l = parseAdd()
    while (peek().t == T.SYM && peek().text in setOf("==", "!=", "<", ">", "<=", ">=")) {
      val t = next()
      l = Bin(t.text, l, parseAdd(), t.line)
    }
    return l
  }

  private fun parseAdd(): Expr {
    var l = parseMul()
    while (isSym("+") || isSym("-")) { val t = next(); l = Bin(t.text, l, parseMul(), t.line) }
    return l
  }

  private fun parseMul(): Expr {
    var l = parseUnary()
    while (isSym("*") || isSym("/") || isSym("%")) { val t = next(); l = Bin(t.text, l, parseUnary(), t.line) }
    return l
  }

  private fun parseUnary(): Expr {
    if (isSym("-")) { val t = next(); return Unary("-", parseUnary(), t.line) }
    return parsePrimary()
  }

  private fun parsePrimary(): Expr {
    val t = next()
    when (t.t) {
      T.NUM -> return Num(t.num, t.line)
      T.STR -> return Str(t.text, t.line)
      T.SYM -> if (t.text == "(") {
        val e = parseExpr()
        expectSym(")")
        return e
      }
      T.ID -> {
        if (t.text == "true") return Num(1.0, t.line)
        if (t.text == "false") return Num(0.0, t.line)
        if (t.text in KEYWORDS) throw err("'${t.text}' can't be used as a value", t)
        if (isSym("(")) {
          p++
          val args = ArrayList<Expr>()
          while (!isSym(")")) {
            args += parseExpr()
            if (isSym(",")) p++ else break
          }
          expectSym(")")
          return Call(t.text, args, t.line)
        }
        return Ref(t.text, t.line)
      }
      T.EOF -> {}
    }
    throw err("expected a value but found ${t.describe()}", t)
  }
}

// ======================================================================================= compile + check

class Compiled(val program: Program?, val error: ScriptError?, val warnings: List<String>) {
  val ok get() = program != null
}

object MechScript {
  val BUILTINS: Map<String, IntRange> = mapOf(
      "min" to 2..8, "max" to 2..8, "abs" to 1..1, "floor" to 1..1, "ceil" to 1..1, "round" to 1..1,
      "sqrt" to 1..1, "sign" to 1..1, "clamp" to 3..3, "lerp" to 3..3, "sin" to 1..1, "cos" to 1..1, "tan" to 1..1,
      "rand" to 0..2, "pulse" to 1..1, "wave" to 1..1, "str" to 1..1, "say" to 1..8,
      "toggle" to 1..1, "approach" to 3..3,
  )

  const val MAX_SOURCE = 12_000

  fun compile(src: String, names: ScriptNames? = null): Compiled {
    if (src.length > MAX_SOURCE) return Compiled(null, ScriptError(1, "The script is too long ($MAX_SOURCE characters at most)."), emptyList())
    val program: Program
    try {
      program = Parser(lex(src)).parseProgram()
    } catch (e: ScriptError) {
      return Compiled(null, e, emptyList())
    } catch (e: StackOverflowError) {
      return Compiled(null, ScriptError(1, "Too many brackets inside each other."), emptyList())
    }
    val warnings = ArrayList<String>()
    try {
      if (names != null) Checker(program, names, warnings).run()
    } catch (e: ScriptError) {
      return Compiled(null, e, warnings)
    } catch (e: StackOverflowError) {
      return Compiled(null, ScriptError(1, "That expression is too long or too deeply nested."), warnings)
    }
    return Compiled(program, null, warnings)
  }

  /** Every name a script assigns anywhere. The editor offers these as channels to link parts to. */
  fun assignedNames(program: Program): Set<String> {
    val out = LinkedHashSet<String>()
    fun walk(list: List<Stmt>) {
      for (s in list) when (s) {
        is Assign -> out += s.name
        is If -> { walk(s.then); walk(s.otherwise) }
        is Repeat -> walk(s.body)
        is After -> walk(s.body)
        is CallStmt -> if (s.call.name == "toggle" || s.call.name == "approach") (s.call.args.firstOrNull() as? Ref)?.let { out += it.name }
        else -> {}
      }
    }
    walk(program.topLevel)
    program.handlers.forEach { walk(it.body) }
    program.defs.values.forEach { walk(it.body) }
    return out
  }
}

/** Finds mistakes a parser can't: unknown functions, wrong argument counts, writes to sensors, names never set. */
private class Checker(val prog: Program, val names: ScriptNames, val warnings: MutableList<String>) {
  private val assigned = HashSet<String>()
  private val warned = HashSet<String>()

  fun run() {
    // first pass: everything the script writes
    assigned += MechScript.assignedNames(prog)
    fun lets(list: List<Stmt>) {
      for (s in list) when (s) {
        is Let -> assigned += s.name
        is If -> { lets(s.then); lets(s.otherwise) }
        is Repeat -> lets(s.body)
        is After -> lets(s.body)
        else -> {}
      }
    }
    lets(prog.topLevel); prog.handlers.forEach { lets(it.body) }; prog.defs.values.forEach { lets(it.body) }

    for (h in prog.handlers) {
      if (h.kind == Kind.PRESS || h.kind == Kind.RELEASE || h.kind == Kind.CHANGE) {
        if (h.name !in names.inputs && h.name !in assigned) {
          warn(h.line, "there is no control called '${h.name}', so this will never run")
        }
      }
      h.expr?.let { expr(it, emptySet()) }
      block(h.body, emptySet())
    }
    for (d in prog.defs.values) block(d.body, d.params.toSet())
    block(prog.topLevel, emptySet())
  }

  private fun warn(line: Int, text: String) {
    if (warned.add("$line:$text")) warnings += "line $line: $text"
  }

  private fun block(list: List<Stmt>, params: Set<String>) {
    val locals = HashSet(params)
    for (s in list) stmt(s, locals)
  }

  private fun stmt(s: Stmt, locals: MutableSet<String>) {
    when (s) {
      is Let -> { expr(s.e, locals); locals += s.name }
      is Assign -> {
        if (s.name in names.readOnly) throw ScriptError(s.line, "'${s.name}' is a sensor you can read but not change")
        if (s.name in names.inputs) warn(s.line, "'${s.name}' is a control; writing to it will be overwritten by your hand")
        if (s.op != "=" && s.name !in locals && s.name !in assigned && s.name !in names.inputs) {
          warn(s.line, "'${s.name}' has no value yet, so ${s.op} starts from 0")
        }
        expr(s.e, locals)
      }
      is If -> { expr(s.cond, locals); block(s.then, locals); block(s.otherwise, locals) }
      is Repeat -> { expr(s.count, locals); block(s.body, locals) }
      is After -> { expr(s.delay, locals); block(s.body, locals) }
      is CallStmt -> expr(s.call, locals)
      is Return -> s.e?.let { expr(it, locals) }
    }
  }

  private fun expr(e: Expr, locals: Set<String>) {
    when (e) {
      is Num, is Str -> {}
      is Ref -> {
        val n = e.name
        if (n in locals || n in assigned || n in names.inputs || n in names.readOnly || n == "time" || n == "dt" || n == "pi" || n == "i") return
        warn(e.line, "'$n' is never set and is not a control or sensor, so it is always 0")
      }
      is Unary -> expr(e.e, locals)
      is Bin -> { expr(e.l, locals); expr(e.r, locals) }
      is Call -> {
        val range = prog.defs[e.name]?.let { it.params.size..it.params.size }
            ?: MechScript.BUILTINS[e.name] ?: names.functions[e.name]
            ?: throw ScriptError(e.line, "there is no function called '${e.name}'")
        if (e.args.size !in range) {
          val want = if (range.first == range.last) "${range.first}" else "${range.first} to ${range.last}"
          throw ScriptError(e.line, "${e.name}() takes $want value(s) but you gave ${e.args.size}")
        }
        if ((e.name == "toggle" || e.name == "approach") && e.args.first() !is Ref) {
          throw ScriptError(e.line, "${e.name}() needs a variable name as its first value")
        }
        e.args.forEachIndexed { i, a ->
          if (!((e.name == "toggle" || e.name == "approach") && i == 0)) expr(a, locals)
        }
      }
    }
  }
}

// ======================================================================================= runtime

private class Scope(val parent: Scope?) {
  val v = HashMap<String, Any>()
  fun owner(name: String): Scope? {
    var s: Scope? = this
    while (s != null) { if (s.v.containsKey(name)) return s; s = s.parent }
    return null
  }
}

private class ReturnSignal(val value: Any?) : RuntimeException(null, null, false, false)

private class Timer(val at: Double, val body: List<Stmt>, val scope: Scope)

/** Runs one compiled program. Feed it control values with [setInput] and call [tick] every frame. */
class ScriptRuntime(private val program: Program, private val host: ScriptHost, seed: Long = 12345L) {
  /** Every variable (controls, things the script set). Actuators and lamps read these. */
  val vars = HashMap<String, Any>()
  var time = 0.0
    private set
  private var dt = 0.0
  private val rng = java.util.Random(seed)
  private val timers = ArrayList<Timer>()
  private val handlers = program.handlers
  private val nextEvery = DoubleArray(handlers.size)
  private val whenPrev = BooleanArray(handlers.size)
  private var steps = 0
  private var depth = 0

  /** Runtime mistakes (division by zero etc.), newest last. Each distinct message is kept once. */
  val errors = ArrayList<String>()

  companion object {
    const val MAX_STEPS = 20_000
    const val MAX_REPEAT = 1_000
    const val MAX_DEPTH = 12
    const val MAX_TIMERS = 200
  }

  fun num(name: String): Double = (vars[name] as? Double) ?: 0.0

  fun start() {
    time = 0.0
    timers.clear()
    for (i in handlers.indices) {
      whenPrev[i] = false
      nextEvery[i] = 0.0
      if (handlers[i].kind == Kind.EVERY) nextEvery[i] = periodOf(handlers[i])
    }
    guarded(0) { execBlock(program.topLevel, Scope(null)) }
    for (h in handlers) if (h.kind == Kind.START) guarded(h.line) { execBlock(h.body, Scope(null)) }
  }

  /** A control changed. Fires `on press / release / change` handlers for [name]. */
  fun setInput(name: String, value: Double) {
    val prev = (vars[name] as? Double) ?: 0.0
    vars[name] = value
    if (value == prev) return
    for (h in handlers) {
      if (h.name != name) continue
      val fire = when (h.kind) {
        Kind.PRESS -> prev < 0.5 && value >= 0.5
        Kind.RELEASE -> prev >= 0.5 && value < 0.5
        Kind.CHANGE -> abs(value - prev) > 0.001
        else -> false
      }
      if (fire) guarded(h.line) { execBlock(h.body, Scope(null)) }
    }
  }

  fun tick(seconds: Double) {
    dt = seconds
    time += seconds
    if (timers.isNotEmpty()) {
      val due = timers.filter { it.at <= time }
      timers.removeAll(due.toSet())
      for (t in due) guarded(0) { execBlock(t.body, Scope(t.scope)) }
    }
    for (i in handlers.indices) {
      val h = handlers[i]
      when (h.kind) {
        Kind.EVERY -> if (time >= nextEvery[i]) {
          nextEvery[i] = time + periodOf(h)
          guarded(h.line) { execBlock(h.body, Scope(null)) }
        }
        Kind.ALWAYS -> guarded(h.line) { execBlock(h.body, Scope(null)) }
        Kind.WHEN -> {
          var now = false
          guarded(h.line) { now = truthy(eval(h.expr!!, Scope(null))) }
          if (now && !whenPrev[i]) guarded(h.line) { execBlock(h.body, Scope(null)) }
          whenPrev[i] = now
        }
        else -> {}
      }
    }
  }

  private fun periodOf(h: Handler): Double {
    var secs = 1.0
    guarded(h.line) {
      val v = toNum(eval(h.expr!!, Scope(null)), h.line)
      secs = if (h.millis) v / 1000.0 else v
    }
    return max(secs, 0.02)
  }

  private fun guarded(line: Int, body: () -> Unit) {
    steps = 0
    depth = 0
    try {
      body()
    } catch (e: ReturnSignal) {
      // a stray `return` outside a def just ends the block
    } catch (e: ScriptError) {
      val msg = "line ${e.line}: ${e.message}"
      if (msg !in errors) {
        errors += msg
        if (errors.size > 20) errors.removeAt(0)
        host.log(msg)
      }
    }
  }

  // ---- statements ------------------------------------------------------------------------------

  private fun tickStep(line: Int) {
    if (++steps > MAX_STEPS) throw ScriptError(line, "this ran for too long (an endless loop?)")
  }

  private fun execBlock(list: List<Stmt>, scope: Scope) {
    for (s in list) exec(s, scope)
  }

  private fun exec(s: Stmt, scope: Scope) {
    tickStep(s.line)
    when (s) {
      is Let -> scope.v[s.name] = eval(s.e, scope)
      is Assign -> assign(s, scope)
      is If -> if (truthy(eval(s.cond, scope))) execBlock(s.then, Scope(scope)) else execBlock(s.otherwise, Scope(scope))
      is Repeat -> {
        val n = min(toNum(eval(s.count, scope), s.line).toInt(), MAX_REPEAT)
        for (i in 0 until n) { scope.v["i"] = i.toDouble(); execBlock(s.body, Scope(scope)) }
      }
      is After -> {
        val d = toNum(eval(s.delay, scope), s.line) / (if (s.millis) 1000.0 else 1.0)
        if (timers.size >= MAX_TIMERS) throw ScriptError(s.line, "too many waiting 'after' blocks")
        timers += Timer(time + max(d, 0.0), s.body, scope)
      }
      is CallStmt -> eval(s.call, scope)
      is Return -> throw ReturnSignal(s.e?.let { eval(it, scope) })
    }
  }

  private fun assign(s: Assign, scope: Scope) {
    val rhs = eval(s.e, scope)
    val owner = scope.owner(s.name)
    val value: Any = if (s.op == "=") rhs else {
      val cur = if (owner != null) owner.v[s.name]!! else (vars[s.name] ?: 0.0)
      val a = toNum(cur, s.line)
      val b = toNum(rhs, s.line)
      when (s.op) { "+=" -> a + b; "-=" -> a - b; "*=" -> a * b; else -> if (b == 0.0) 0.0 else a / b }
    }
    if (owner != null) owner.v[s.name] = value
    else {
      if (host.read(s.name) != null || s.name == "time" || s.name == "dt" || s.name == "pi") {
        throw ScriptError(s.line, "'${s.name}' is a sensor you can read but not change")
      }
      vars[s.name] = value
    }
  }

  // ---- expressions -----------------------------------------------------------------------------

  private fun truthy(v: Any?) = when (v) { is Double -> v != 0.0; is String -> v.isNotEmpty(); else -> false }

  private fun toNum(v: Any?, line: Int): Double = when (v) {
    is Double -> v
    is String -> v.toDoubleOrNull() ?: throw ScriptError(line, "\"$v\" is text, not a number")
    else -> 0.0
  }

  private fun norm(v: Any?): Any = when (v) {
    null -> 0.0
    is Double -> v
    is Number -> v.toDouble()
    is Boolean -> if (v) 1.0 else 0.0
    is String -> v
    else -> 0.0
  }

  private fun fmt(v: Any): String =
      if (v is Double) { if (v == floor(v) && abs(v) < 1e9) v.toLong().toString() else String.format(java.util.Locale.ROOT, "%.3f", v).trimEnd('0').trimEnd('.') } else v.toString()

  private fun eval(e: Expr, scope: Scope): Any {
    tickStep(e.line)
    return when (e) {
      is Num -> e.v
      is Str -> e.v
      is Ref -> {
        val local = scope.owner(e.name)
        when {
          local != null -> local.v[e.name]!!
          vars.containsKey(e.name) -> vars[e.name]!!
          e.name == "time" -> time
          e.name == "dt" -> dt
          e.name == "pi" -> Math.PI
          else -> norm(host.read(e.name))
        }
      }
      is Unary -> {
        val v = eval(e.e, scope)
        if (e.op == "!") (if (truthy(v)) 0.0 else 1.0) else -toNum(v, e.line)
      }
      is Bin -> binary(e, scope)
      is Call -> call(e, scope)
    }
  }

  private fun binary(e: Bin, scope: Scope): Any {
    if (e.op == "and") { val l = eval(e.l, scope); return if (!truthy(l)) 0.0 else (if (truthy(eval(e.r, scope))) 1.0 else 0.0) }
    if (e.op == "or") { val l = eval(e.l, scope); return if (truthy(l)) 1.0 else (if (truthy(eval(e.r, scope))) 1.0 else 0.0) }
    val l = eval(e.l, scope)
    val r = eval(e.r, scope)
    if (e.op == "+" && (l is String || r is String)) return fmt(l) + fmt(r)
    if (e.op == "==") return if (l is String || r is String) (if (fmt(l) == fmt(r)) 1.0 else 0.0) else (if (l == r) 1.0 else 0.0)
    if (e.op == "!=") return if (l is String || r is String) (if (fmt(l) != fmt(r)) 1.0 else 0.0) else (if (l != r) 1.0 else 0.0)
    val a = toNum(l, e.line)
    val b = toNum(r, e.line)
    return when (e.op) {
      "+" -> a + b
      "-" -> a - b
      "*" -> a * b
      "/" -> if (b == 0.0) 0.0 else a / b // never crash a mech over a divide by zero
      "%" -> if (b == 0.0) 0.0 else a % b
      "<" -> if (a < b) 1.0 else 0.0
      ">" -> if (a > b) 1.0 else 0.0
      "<=" -> if (a <= b) 1.0 else 0.0
      ">=" -> if (a >= b) 1.0 else 0.0
      else -> throw ScriptError(e.line, "unknown operator ${e.op}")
    }
  }

  private fun call(e: Call, scope: Scope): Any {
    val name = e.name
    // special forms that take a variable name rather than its value
    if (name == "toggle") {
      val v = (e.args[0] as Ref).name
      val owner = scope.owner(v)
      val cur = if (owner != null) toNum(owner.v[v], e.line) else num(v)
      val nv = if (cur >= 0.5) 0.0 else 1.0
      if (owner != null) owner.v[v] = nv else vars[v] = nv
      return nv
    }
    if (name == "approach") {
      val v = (e.args[0] as Ref).name
      val target = toNum(eval(e.args[1], scope), e.line)
      val speed = abs(toNum(eval(e.args[2], scope), e.line))
      val owner = scope.owner(v)
      val cur = if (owner != null) toNum(owner.v[v], e.line) else num(v)
      val step = speed * dt
      val nv = if (abs(target - cur) <= step) target else cur + sign(target - cur) * step
      if (owner != null) owner.v[v] = nv else vars[v] = nv
      return nv
    }
    val user = program.defs[name]
    if (user != null) {
      if (e.args.size != user.params.size) throw ScriptError(e.line, "$name() takes ${user.params.size} value(s) but you gave ${e.args.size}")
      if (++depth > MAX_DEPTH) throw ScriptError(e.line, "$name() calls itself too deeply")
      val s = Scope(null)
      user.params.forEachIndexed { i, p -> s.v[p] = eval(e.args[i], scope) }
      var result: Any = 0.0
      try { execBlock(user.body, s) } catch (r: ReturnSignal) { result = norm(r.value) } finally { depth-- }
      return result
    }
    val args = e.args.map { eval(it, scope) }
    fun n(i: Int) = toNum(args[i], e.line)
    return when (name) {
      "min" -> args.indices.minOf { n(it) }
      "max" -> args.indices.maxOf { n(it) }
      "abs" -> abs(n(0))
      "floor" -> floor(n(0))
      "ceil" -> ceil(n(0))
      "round" -> Math.round(n(0)).toDouble()
      "sqrt" -> sqrt(max(0.0, n(0)))
      "sign" -> sign(n(0))
      "clamp" -> n(0).coerceIn(min(n(1), n(2)), max(n(1), n(2)))
      "lerp" -> n(0) + (n(1) - n(0)) * n(2)
      "sin" -> sin(Math.toRadians(n(0)))
      "cos" -> cos(Math.toRadians(n(0)))
      "tan" -> tan(Math.toRadians(n(0)))
      "rand" -> when (args.size) { 0 -> rng.nextDouble(); 1 -> rng.nextDouble() * n(0); else -> n(0) + rng.nextDouble() * (n(1) - n(0)) }
      "pulse" -> if (n(0) <= 0.0) 0.0 else if ((time % n(0)) < n(0) / 2.0) 1.0 else 0.0
      "wave" -> if (n(0) <= 0.0) 0.0 else 0.5 + 0.5 * sin(Math.toRadians(360.0 * time / n(0)))
      "str" -> fmt(args[0])
      "say" -> { host.log(args.joinToString(" ") { fmt(it) }); 0.0 }
      else -> norm(host.call(name, args))
    }
  }
}
