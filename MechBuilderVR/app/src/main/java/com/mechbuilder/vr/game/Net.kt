package com.mechbuilder.vr.game

import android.content.Context
import android.net.wifi.WifiManager
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.Inet4Address
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.LinkedBlockingQueue

object NetConfig {
  const val DISCOVERY_PORT = 47800 // UDP: hosts announce themselves here
  const val GAME_PORT = 47801 // TCP: lobby and match traffic
  const val MAX_PLAYERS = 8
  const val PROTOCOL = 1
}

/** One message from a peer. [from] is that peer's id (0 = the host, when you are a client). */
class NetMessage(val from: Int, val json: JSONObject) {
  val type: String get() = json.optString("t")
}

/** One message per line. A line longer than this is not a game message: the peer is dropped instead of buffered. */
private const val MAX_LINE = 1_000_000

private fun BufferedReader.readLineBounded(max: Int): String? {
  val sb = StringBuilder()
  while (true) {
    val c = read()
    if (c < 0) return if (sb.isEmpty()) null else sb.toString()
    if (c == '\n'.code) return sb.toString()
    if (sb.length >= max) throw java.io.IOException("line too long")
    sb.append(c.toChar())
  }
}

/**
 * Local-network multiplayer: one player hosts, the others join over Wi-Fi.
 *
 *  - Hosts announce themselves with a UDP broadcast once a second; [servers] lists what is heard.
 *  - Joining opens a TCP connection to the host. Everything is one JSON object per line.
 *  - The host relays: whatever a client sends for others to see goes to the host first.
 *
 * All socket work happens on background threads. The game thread only calls [poll] and the send functions.
 * Playing over the internet needs a server that both sides can reach; this class is the part that
 * would talk to it (swap the sockets for a relay connection and keep the same messages).
 */
class Net(private val context: Context) {
  private class Peer(val id: Int, val socket: Socket, private val inbox: ConcurrentLinkedQueue<NetMessage>, private val onClosed: (Peer) -> Unit) {
    private val out = LinkedBlockingQueue<String>()
    @Volatile var alive = true

    init {
      Thread({
        try {
          val r = BufferedReader(InputStreamReader(socket.getInputStream(), Charsets.UTF_8))
          while (alive) {
            val line = r.readLineBounded(MAX_LINE) ?: break
            val json = try { JSONObject(line) } catch (e: Exception) { continue } // ignore garbage lines
            inbox.add(NetMessage(id, json))
          }
        } catch (e: Exception) {
        } finally { close() }
      }, "net-read-$id").apply { isDaemon = true; start() }
      Thread({
        try {
          val w = socket.getOutputStream()
          while (alive) {
            val s = out.take()
            if (!alive) break
            w.write((s + "\n").toByteArray(Charsets.UTF_8))
            w.flush()
          }
        } catch (e: Exception) {
        } finally { close() }
      }, "net-write-$id").apply { isDaemon = true; start() }
    }

    fun send(j: JSONObject) {
      if (alive && out.size < 500) out.offer(j.toString())
    }

    fun close() {
      if (!alive) return
      alive = false
      runCatching { socket.close() }
      out.offer("")
      onClosed(this)
    }
  }

  private val inbox = ConcurrentLinkedQueue<NetMessage>()
  private val peers = ConcurrentHashMap<Int, Peer>() // host side: connected clients
  @Volatile private var toHost: Peer? = null // client side
  @Volatile private var server: ServerSocket? = null
  @Volatile private var beaconOn = false
  @Volatile private var listenOn = false
  @Volatile private var nextId = 1
  private var multicast: WifiManager.MulticastLock? = null

  @Volatile var isHost = false
    private set

  /** Called by the beacon thread each second for the announcement text. Set by the game. */
  @Volatile var beaconInfo: () -> JSONObject = { JSONObject() }

  private class Heard(val info: ServerInfo, val at: Long)
  private val heard = ConcurrentHashMap<String, Heard>()

  /** Games currently announcing themselves on the network (heard within the last 4 seconds). */
  fun servers(): List<ServerInfo> {
    val now = System.currentTimeMillis()
    return heard.values.filter { now - it.at < 4000 }.map { it.info }.sortedBy { it.name }
  }

  fun poll(): NetMessage? = inbox.poll()

  val clientCount get() = peers.size

  /** This device's Wi-Fi address, shown to the host so friends can type it if discovery is blocked. */
  fun localAddress(): String? = try {
    NetworkInterface.getNetworkInterfaces().toList().flatMap { it.inetAddresses.toList() }
        .firstOrNull { !it.isLoopbackAddress && it is Inet4Address }?.hostAddress
  } catch (e: Exception) {
    null
  }

  // ---- host -----------------------------------------------------------------------------------

  fun startHost(): Boolean {
    stop()
    return try {
      val ss = ServerSocket()
      ss.reuseAddress = true
      ss.bind(InetSocketAddress(NetConfig.GAME_PORT))
      server = ss
      isHost = true
      nextId = 1
      Thread({
        try {
          while (!ss.isClosed) {
            val s = ss.accept()
            if (peers.size >= NetConfig.MAX_PLAYERS - 1) { runCatching { s.close() }; continue }
            s.tcpNoDelay = true
            val id = nextId++
            peers[id] = Peer(id, s, inbox) { p ->
              peers.remove(p.id)
              inbox.add(NetMessage(p.id, JSONObject().put("t", "_closed")))
            }
            inbox.add(NetMessage(id, JSONObject().put("t", "_opened")))
          }
        } catch (e: Exception) {
        }
      }, "net-accept").apply { isDaemon = true; start() }
      startBeacon()
      true
    } catch (e: Exception) {
      stop()
      false
    }
  }

  fun sendTo(id: Int, j: JSONObject) { peers[id]?.send(j) }

  /** Host only: sends to every client except [except]. */
  fun broadcast(j: JSONObject, except: Int = -1) {
    for ((id, p) in peers) if (id != except) p.send(j)
  }

  // ---- client ---------------------------------------------------------------------------------

  /** Connects on a background thread. [done] runs on that thread with true on success. */
  fun join(address: String, port: Int, done: (Boolean) -> Unit) {
    stop()
    Thread({
      var ok = false
      try {
        val s = Socket()
        s.connect(InetSocketAddress(address, port), 4000)
        s.tcpNoDelay = true
        toHost = Peer(0, s, inbox) {
          toHost = null
          inbox.add(NetMessage(0, JSONObject().put("t", "_closed")))
        }
        ok = true
      } catch (e: Exception) {
      }
      done(ok)
    }, "net-join").apply { isDaemon = true; start() }
  }

  fun sendToHost(j: JSONObject) { toHost?.send(j) }

  val connectedToHost get() = toHost?.alive == true

  // ---- discovery ------------------------------------------------------------------------------

  private fun wifi() = context.applicationContext.getSystemService(Context.WIFI_SERVICE) as? WifiManager

  private fun broadcastTargets(): List<InetAddress> {
    val out = ArrayList<InetAddress>()
    out += InetAddress.getByName("255.255.255.255")
    try {
      @Suppress("DEPRECATION")
      val d = wifi()?.dhcpInfo
      if (d != null && d.netmask != 0) {
        val b = (d.ipAddress and d.netmask) or d.netmask.inv()
        out += InetAddress.getByAddress(byteArrayOf((b and 0xff).toByte(), (b shr 8 and 0xff).toByte(), (b shr 16 and 0xff).toByte(), (b shr 24 and 0xff).toByte()))
      }
    } catch (e: Exception) {
    }
    return out
  }

  private fun startBeacon() {
    beaconOn = true
    Thread({
      var sock: DatagramSocket? = null
      try {
        sock = DatagramSocket().apply { broadcast = true }
        while (beaconOn) {
          val text = beaconInfo().put("t", "mechvr").put("v", NetConfig.PROTOCOL).put("port", NetConfig.GAME_PORT).toString().toByteArray(Charsets.UTF_8)
          for (a in broadcastTargets()) {
            try { sock.send(DatagramPacket(text, text.size, a, NetConfig.DISCOVERY_PORT)) } catch (e: Exception) { }
          }
          Thread.sleep(1000)
        }
      } catch (e: Exception) {
      } finally { runCatching { sock?.close() } }
    }, "net-beacon").apply { isDaemon = true; start() }
  }

  /** Starts listening for announcements. Safe to call again. */
  fun startBrowsing() {
    if (listenOn) return
    listenOn = true
    try {
      multicast = wifi()?.createMulticastLock("mechvr")?.apply { setReferenceCounted(false); acquire() }
    } catch (e: Exception) {
    }
    Thread({
      var sock: DatagramSocket? = null
      try {
        sock = DatagramSocket(null as java.net.SocketAddress?).apply {
          reuseAddress = true
          broadcast = true
          soTimeout = 500
          bind(InetSocketAddress(NetConfig.DISCOVERY_PORT))
        }
        val buf = ByteArray(2048)
        while (listenOn) {
          try {
            val p = DatagramPacket(buf, buf.size)
            sock.receive(p)
            val j = JSONObject(String(p.data, 0, p.length, Charsets.UTF_8))
            if (j.optString("t") != "mechvr" || j.optInt("v") != NetConfig.PROTOCOL) continue
            val addr = p.address.hostAddress ?: continue
            val info = ServerInfo(j.optString("name", "Game"), addr, j.optInt("port", NetConfig.GAME_PORT), j.optInt("players", 1), j.optInt("max", NetConfig.MAX_PLAYERS), j.optString("map", ""), j.optString("state", "lobby"))
            heard[info.key] = Heard(info, System.currentTimeMillis())
          } catch (e: java.net.SocketTimeoutException) {
          } catch (e: org.json.JSONException) {
          }
        }
      } catch (e: Exception) {
      } finally { runCatching { sock?.close() } }
    }, "net-listen").apply { isDaemon = true; start() }
  }

  fun stopBrowsing() {
    listenOn = false
    heard.clear()
    runCatching { multicast?.release() }
    multicast = null
  }

  /** Drops every connection and stops announcing. Browsing is left as it is. */
  fun stop() {
    beaconOn = false
    isHost = false
    runCatching { server?.close() }
    server = null
    for (p in peers.values) p.close()
    peers.clear()
    toHost?.close()
    toHost = null
    inbox.clear()
  }

  fun shutdown() {
    stop()
    stopBrowsing()
  }
}
