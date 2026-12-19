import java.security.MessageDigest

plugins { kotlin("jvm") version "2.4.21" }

dependencyLocking {
    lockAllConfigurations()
}

kotlin {
    jvmToolchain(17)
    sourceSets.main {
        kotlin.srcDir("../../native-app/app/src/main/java")
        kotlin.include("com/atomgroup/astraserver/LinuxStatus.kt", "com/atomgroup/astraserver/sshlab/**")
    }
}
dependencies {
    implementation("com.github.mwiede:jsch:2.28.9") { isTransitive = false }
}
tasks.register<JavaExec>("checkSessionLimits") {
    dependsOn(tasks.named("testClasses"))
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("com.atomgroup.astraserver.sshlab.SessionLimitsCheckKt")
}

tasks.register<JavaExec>("checkRealSsh") {
    dependsOn(tasks.named("testClasses"))
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("com.atomgroup.astraserver.sshlab.RealSshCheckKt")
}
val recordJschDigest = tasks.register("recordJschDigest") {
    doLast {
        val jars = configurations.runtimeClasspath.get().files.filter { it.name == "jsch-2.28.9.jar" }
        check(jars.size == 1) { "JSCH_JAR_MISSING_OR_DUPLICATED" }
        val jar = jars.single()
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(jar.readBytes()).joinToString("") { "%02x".format(it.toInt() and 0xff) }
        val forceMismatch = providers.gradleProperty("astraTestForceJschDigestMismatch").isPresent
        val expectedDigest = if (forceMismatch) "0".repeat(64)
            else "c474d2eaebc8b7d9ff019d9bec37ede5d8d9a102ceae5fcec39b79cee0402c98"
        check(digest == expectedDigest) {
            "JSCH_JAR_SHA256_MISMATCH"
        }
        println("JSCH_JAR_SHA256_PASS=$digest")
    }
}
tasks.named("testClasses") { dependsOn(recordJschDigest) }
tasks.named("check") { dependsOn(recordJschDigest) }
