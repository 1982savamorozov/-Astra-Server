package com.atomgroup.astraserver

import java.io.File

fun verifyStatusFixtures(lines: List<String>): Int {
    require(lines.isNotEmpty())
    var count = 0
    for (line in lines) {
        val (name, scope, expected, json) = line.split('\t', limit = 4)
        val result = try { LinuxStatusDecoder.decode(json.toByteArray(Charsets.UTF_8), scope) }
        catch (_: IllegalArgumentException) { null }
        check((result != null) == (expected == "accept")) { "Fixture failed: $name" }
        if (name == "valid") {
            check(result?.uptimeSeconds == 123L && result.memoryTotalBytes == 102400L &&
                result.memoryAvailableBytes == 25600L && result.rootTotalBytes == 409600L &&
                result.rootAvailableBytes == 81920L)
        }
        count++
    }
    return count
}

fun main(args: Array<String>) {
    val lines = File(args[0]).readLines()
    println("SHARED_STATUS_FIXTURES_PASS count=${verifyStatusFixtures(lines)}")
    val raw = lines.first().split('\t', limit = 4)[3].toByteArray()
    check(runCatching { LinuxStatusDecoder.decode(raw + ByteArray(1025), "debian") }.isFailure)
    check(runCatching { LinuxStatusDecoder.decode(byteArrayOf(-1), "debian") }.isFailure)
    println("BYTE_BOUNDARY_PASS count=2")
    if (args.size == 2) {
        val live = LinuxStatusDecoder.decode(File(args[1]).readBytes(), "debian")
        check(live.uptimeSeconds != null)
        println("LINUX_TO_KOTLIN_LIVE_PASS")
    }
}
