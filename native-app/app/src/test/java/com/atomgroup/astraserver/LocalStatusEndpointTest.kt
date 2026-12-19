package com.atomgroup.astraserver

import java.util.Base64
import org.junit.Assert.*
import org.junit.Test

class LocalStatusEndpointTest {
    private fun pin(seed: Byte = 1): ByteArray =
        byteArrayOf(0, 0, 0, 11) + "ssh-ed25519".toByteArray(Charsets.US_ASCII) +
            byteArrayOf(0, 0, 0, 32) + ByteArray(32) { seed }

    private fun record(raw: ByteArray = pin()) = "ssh-ed25519 " + Base64.getEncoder().encodeToString(raw)

    @Test fun validScopedEndpointUsesOnlyLoopback() {
        val endpoint = requireNotNull(LocalStatusEndpoint.parse(LinuxScope.TERMUX, "8022", "astra", record()))
        assertEquals(LinuxScope.TERMUX, endpoint.scope)
        assertEquals("127.0.0.1", endpoint.host)
        assertEquals(8022, endpoint.port)
        assertEquals("astra", endpoint.user)
        assertArrayEquals(pin(), endpoint.hostPin())
    }

    @Test fun invalidPortsRejected() {
        for (port in listOf("", "22", "1023", "65536", "-1", "1e4", "8022 ", "123456789")) {
            assertNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, port, "astra", record()))
        }
        for (port in listOf("1024", "65535")) {
            assertNotNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, port, "astra", record()))
        }
    }

    @Test fun invalidUsersRejected() {
        for (user in listOf("", "-oProxyCommand", "a b", "a@b", "a\n", "a".repeat(33))) {
            assertNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, "8022", user, record()))
        }
    }

    @Test fun onlyExactEd25519PublicKeyRecordAccepted() {
        val wrongPrefix = pin().also { it[3] = 10 }
        for (text in listOf("", "-----BEGIN OPENSSH PRIVATE KEY-----", record(wrongPrefix),
            record(ByteArray(50)), record() + " comment", record() + "\n" + record(),
            record().replace("ssh-ed25519", "ssh-rsa"), "a".repeat(129))) {
            assertNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, "8022", "astra", text))
        }
        assertNotNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, "8022", "astra", record() + "\n"))
    }

    @Test fun separateScopesAndDefensivePinCopy() {
        val termux = requireNotNull(LocalStatusEndpoint.parse(LinuxScope.TERMUX, "8022", "termux", record(pin(1))))
        val debian = requireNotNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, "2222", "debian", record(pin(2))))
        termux.hostPin().fill(0)
        assertArrayEquals(pin(1), termux.hostPin())
        assertArrayEquals(pin(2), debian.hostPin())
        assertEquals(LinuxScope.DEBIAN, debian.scope)
        assertEquals(2222, debian.port)
    }
}
