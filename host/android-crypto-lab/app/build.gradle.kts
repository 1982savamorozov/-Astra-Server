import java.security.MessageDigest

plugins { id("com.android.application") }
android {
    namespace = "com.atomgroup.astraserver.cryptolab"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.atomgroup.astraserver.cryptolab"
        minSdk = 28
        targetSdk = 36
        versionCode = 1
        versionName = "1-lab"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    packaging.resources.excludes += setOf("META-INF/versions/**")
}
val probeJars = configurations.create("probeJars") { isTransitive = false }
dependencies {
    for (coordinate in listOf("com.github.mwiede:jsch:2.28.9", "org.bouncycastle:bcprov-jdk18on:1.87")) {
        implementation(coordinate) { isTransitive = false }
        add("probeJars", coordinate)
    }
}
val checkProbeJars = tasks.register("checkProbeJars") {
    doLast {
        val expected = mapOf(
            "jsch-2.28.9.jar" to "c474d2eaebc8b7d9ff019d9bec37ede5d8d9a102ceae5fcec39b79cee0402c98",
            "bcprov-jdk18on-1.87.jar" to "12d2d3dd82a9ec15e92ec7c7943ee64f6097c6dc12c07e984f1693b77565b9aa"
        )
        val jars = probeJars.resolve().associateBy { it.name }
        check(jars.keys == expected.keys) { "LAB_DEPENDENCY_SET_MISMATCH" }
        for ((name, file) in jars.toSortedMap()) {
            val sha = MessageDigest.getInstance("SHA-256").digest(file.readBytes())
                .joinToString("") { "%02x".format(it.toInt() and 255) }
            val forcedMismatch = providers.gradleProperty("astraTestForceProbeJarDigestMismatch").orNull == name
            val expectedDigest = if (forcedMismatch) "0".repeat(64) else expected.getValue(name)
            check(sha == expectedDigest) { "LAB_DEPENDENCY_DIGEST_MISMATCH:$name" }
            println("PROBE_JAR_SHA256_PASS $name $sha")
        }
    }
}
tasks.named("preBuild") { dependsOn(checkProbeJars) }
