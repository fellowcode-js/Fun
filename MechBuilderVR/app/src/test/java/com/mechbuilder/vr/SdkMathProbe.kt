package com.mechbuilder.vr

import com.meta.spatial.core.Quaternion
import com.meta.spatial.core.Vector3
import org.junit.Test

class SdkMathProbe {
  @Test fun probe() {
    println("PROBE forward=" + Vector3.Forward + " up=" + Vector3.Up + " right=" + Vector3.Right)
    val a = Math.toRadians(35.0)
    val q = Quaternion(Math.cos(a / 2).toFloat(), Math.sin(a / 2).toFloat(), 0f, 0f)
    println("PROBE qx35*Y=" + (q * Vector3(0f, 1f, 0f)) + " qx35*Z=" + (q * Vector3(0f, 0f, 1f)))
    println("PROBE euler(30,0,0)*Z=" + (Quaternion(30f, 0f, 0f) * Vector3(0f, 0f, 1f)) + " euler(0,90,0)*Z=" + (Quaternion(0f, 90f, 0f) * Vector3(0f, 0f, 1f)))
  }
}
