plugins {
  alias(libs.plugins.android.application)
  alias(libs.plugins.jetbrains.kotlin.android)
  alias(libs.plugins.meta.spatial.plugin)
  alias(libs.plugins.compose.compiler)
}

android {
  namespace = "com.mechbuilder.vr"
  compileSdk = 34

  defaultConfig {
    applicationId = "com.mechbuilder.vr"
    minSdk = 34 // Horizon OS is Android 14
    targetSdk = 34
    versionCode = 1
    versionName = "0.1"
    ndk { abiFilters += "arm64-v8a" } // Quest is arm64 only
  }

  packaging {
    // Compress native libraries and dex inside the APK (a smaller download; Android extracts the libraries on install).
    jniLibs.useLegacyPackaging = true
    dex.useLegacyPackaging = true
    resources.excludes += listOf("META-INF/LICENSE*", "META-INF/NOTICE*", "META-INF/DEPENDENCIES", "META-INF/AL2.0", "META-INF/LGPL2.1", "DebugProbesKt.bin", "kotlin-tooling-metadata.json")
  }

  lint {
    abortOnError = false
    checkReleaseBuilds = false
  }

  buildTypes {
    // "slim": the smallest installable build. Code is shrunk with R8 (no obfuscation, no optimisation) and signed with the debug key.
    create("slim") {
      initWith(getByName("release"))
      isMinifyEnabled = true
      isShrinkResources = true
      proguardFiles(getDefaultProguardFile("proguard-android.txt"), "proguard-rules.pro")
      signingConfig = signingConfigs.getByName("debug")
      matchingFallbacks += "release"
    }
    release {
      isMinifyEnabled = false
      proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
    }
  }
  buildFeatures {
    compose = true
    buildConfig = true
  }
  compileOptions {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
  }
  kotlinOptions { jvmTarget = "17" }
  testOptions {
    unitTests.isIncludeAndroidResources = true
    unitTests.all {
      it.systemProperty("robolectric.dependency.repo.url", "https://maven-central.storage-download.googleapis.com/maven2")
      it.systemProperty("robolectric.graphicsMode", "NATIVE")
      it.systemProperty("roborazzi.test.record", "true")
      it.maxHeapSize = "4g"
      it.maxParallelForks = 2
      it.forkEvery = 1
      System.getProperty("qa.histo")?.let { v -> it.systemProperty("qa.histo", v) }
      System.getProperty("qa.max")?.let { v -> it.systemProperty("qa.max", v) }
    }
  }
}

dependencies {
  implementation(libs.androidx.core.ktx)

  // compose (the mech bay panel)
  implementation(libs.androidx.activity.compose)
  implementation(platform(libs.androidx.compose.bom))
  implementation(libs.androidx.ui)
  implementation(libs.androidx.ui.graphics)
  implementation(libs.androidx.material3)
  implementation(libs.meta.spatial.sdk.compose)
  implementation(libs.meta.spatial.sdk.base)
  implementation(libs.meta.spatial.sdk.toolkit)
  implementation(libs.meta.spatial.sdk.vr)

  testImplementation("junit:junit:4.13.2")
  testImplementation("org.json:json:20231013") // the Android stubs of org.json do nothing on the JVM
  // UI screenshots of the Compose panels on the JVM (./gradlew testDebugUnitTest --tests '*PanelShots*')
  testImplementation("org.robolectric:robolectric:4.14.1")
  testImplementation("androidx.test:core:1.6.1")
  testImplementation("io.mockk:mockk:1.13.13")
  testImplementation("io.github.takahirom.roborazzi:roborazzi:1.43.0")
  testImplementation("io.github.takahirom.roborazzi:roborazzi-compose:1.43.0")
  testImplementation(platform(libs.androidx.compose.bom))
  testImplementation("androidx.compose.ui:ui-test-junit4")
  debugImplementation("androidx.compose.ui:ui-test-manifest")
}

spatial { allowUsageDataCollection.set(false) }
