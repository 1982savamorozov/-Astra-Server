package com.atomgroup.astraserver.sshlab

import java.io.File
import java.util.Base64

fun main() {
    val directory = File(requireNotNull(System.getenv("ASTRA_SSH_LAB_DIR")))
    val port = requireNotNull(System.getenv("ASTRA_SSH_LAB_PORT")).toInt()
    fun pin(name: String): ByteArray = Base64.getDecoder().decode(
        File(directory, "$name.pub").readText().trim().split(Regex("\\s+"))[1])
    val correctPin = pin("host")
    fun read(name: String, hostPin: ByteArray = correctPin, scope: String = "debian"): LabResult {
        val key = File(directory, name).readBytes()
        return try { JschStatusPeer.read(port, "astra", hostPin, key, scope) }
        finally { key.fill(0) }
    }
    fun failure(name: String, expected: LabResult.Failure) {
        val result = read(name)
        check(result == expected) {
            "Unexpected failure category: $name, expected $expected, got " +
                if (result is LabResult.Failure) result.name else "UNEXPECTED_DATA"
        }
        println("REAL_SSH_" + name.uppercase() + "_PASS")
    }
    val good = read("good")
    check(good is LabResult.Data && good.status.scope == "debian" && good.status.uptimeSeconds != null) {
        "VALID_SESSION_FAILED category=" + if (good is LabResult.Failure) good.name else "INVALID_METRICS"
    }
    println("REAL_SSH_VALID_PASS")
    val wrongPin = read("good", pin("wrong_host"))
    check(wrongPin == LabResult.Failure.PIN_MISMATCH) {
        "WRONG_PIN_FAILED category=" + if (wrongPin is LabResult.Failure) wrongPin.name else "UNEXPECTED_DATA"
    }
    println("REAL_SSH_WRONG_PIN_PASS")
    failure("wrong_key", LabResult.Failure.SESSION_FAILED)
    check(read("good", scope = "termux") == LabResult.Failure.INVALID_STATUS)
    println("REAL_SSH_WRONG_SCOPE_PASS")
    failure("stdout", LabResult.Failure.OUTPUT_REJECTED)
    failure("stderr", LabResult.Failure.OUTPUT_REJECTED)
    failure("invalid", LabResult.Failure.INVALID_STATUS)
    failure("exit", LabResult.Failure.COMMAND_FAILED)
    val started = System.nanoTime()
    failure("timeout", LabResult.Failure.DEADLINE_OR_CLOSED)
    val elapsed = (System.nanoTime() - started) / 1_000_000
    check(elapsed in 8000..15000) { "Unexpected timeout duration: $elapsed ms" }
    println("REAL_SSH_SESSION_PASS checks=9")
}
