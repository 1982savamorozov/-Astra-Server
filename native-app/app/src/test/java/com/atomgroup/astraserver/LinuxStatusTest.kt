package com.atomgroup.astraserver

import org.junit.Test

class LinuxStatusTest {
    @Test fun sharedStatusContract() {
        val lines = requireNotNull(javaClass.getResourceAsStream("/status-v1-fixtures.tsv"))
            .bufferedReader(Charsets.UTF_8).use { it.readLines() }
        check(verifyStatusFixtures(lines) == 28)
        val raw = lines.first().split('\t', limit = 4)[3].toByteArray()
        check(runCatching { LinuxStatusDecoder.decode(raw + ByteArray(1025), "debian") }.isFailure)
        check(runCatching { LinuxStatusDecoder.decode(byteArrayOf(-1), "debian") }.isFailure)
    }
}
