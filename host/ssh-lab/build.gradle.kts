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
