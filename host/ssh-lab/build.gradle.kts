import java.security.MessageDigest

plugins { kotlin("jvm") version "2.3.10" }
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
tasks.register("recordJschDigest") {
    doLast {
        val jar = configurations.runtimeClasspath.get().files.single { it.name == "jsch-2.28.9.jar" }
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(jar.readBytes()).joinToString("") { "%02x".format(it.toInt() and 0xff) }
        println("JSCH_JAR_SHA256=$digest")
    }
}
