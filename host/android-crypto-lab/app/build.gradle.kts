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
        val jars = probeJars.resolve().associateBy { it.name }
        check(jars.keys == setOf("jsch-2.28.9.jar", "bcprov-jdk18on-1.87.jar"))
        for ((name, file) in jars.toSortedMap()) {
            val sha = MessageDigest.getInstance("SHA-256").digest(file.readBytes())
                .joinToString("") { "%02x".format(it.toInt() and 255) }
            if (name == "jsch-2.28.9.jar") {
                check(sha == "c474d2eaebc8b7d9ff019d9bec37ede5d8d9a102ceae5fcec39b79cee0402c98")
            }
            println("PROBE_JAR_SHA256 " + name + " " + sha)
        }
    }
}
tasks.named("preBuild") { dependsOn(checkProbeJars) }
