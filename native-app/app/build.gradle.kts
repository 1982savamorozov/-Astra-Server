import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
android {
    namespace = "com.atomgroup.astraserver"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.atomgroup.astraserver"
        minSdk = 28
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0-dev"
    }
    sourceSets.getByName("main").java.srcDir("../../host/battery/src/main/java")
    buildFeatures { compose = true }
    packaging.resources.excludes += setOf("META-INF/versions/**")
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
kotlin { jvmToolchain(17) }
val probeJars = configurations.create("probeJars") { isTransitive = false }
dependencies {
    for (coordinate in listOf("com.github.mwiede:jsch:2.28.9", "org.bouncycastle:bcprov-jdk18on:1.87")) {
        implementation(coordinate) { isTransitive = false }
        add("probeJars", coordinate)
    }
    implementation(platform("androidx.compose:compose-bom:2025.10.00"))
    implementation("androidx.activity:activity-compose:1.11.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("org.connectbot:termlib:0.4.0")
    testImplementation("junit:junit:4.13.2")
}

val checkProbeJars = tasks.register("checkProbeJars") {
    doLast {
        val jars = probeJars.resolve().associateBy { it.name }
        check(jars.keys == setOf("jsch-2.28.9.jar", "bcprov-jdk18on-1.87.jar"))
        for ((name, file) in jars.toSortedMap()) {
            val sha = MessageDigest.getInstance("SHA-256").digest(file.readBytes())
                .joinToString("") { "%02x".format(it.toInt() and 255) }
            val expected = mapOf(
                "jsch-2.28.9.jar" to "c474d2eaebc8b7d9ff019d9bec37ede5d8d9a102ceae5fcec39b79cee0402c98",
                "bcprov-jdk18on-1.87.jar" to "12d2d3dd82a9ec15e92ec7c7943ee64f6097c6dc12c07e984f1693b77565b9aa"
            )
            check(sha == expected.getValue(name)) { "PRODUCT_DEPENDENCY_DIGEST_MISMATCH" }
            println("PROBE_JAR_SHA256 " + name + " " + sha)
        }
    }
}
tasks.named("preBuild") { dependsOn(checkProbeJars) }
