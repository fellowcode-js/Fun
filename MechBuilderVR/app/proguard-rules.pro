# R8 is used only to drop unused code (the "slim" build). Nothing is renamed or rewritten, because the Meta
# Spatial SDK looks classes up by name from native code.
-dontobfuscate
-dontoptimize
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod,RuntimeVisibleAnnotations
-keep class com.meta.** { *; }
-keep class com.oculus.** { *; }
-keep class com.mechbuilder.vr.** { *; }
-keepclassmembers class * { native <methods>; }
-dontwarn **
