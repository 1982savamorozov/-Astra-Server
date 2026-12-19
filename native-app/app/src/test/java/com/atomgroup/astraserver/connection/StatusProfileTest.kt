package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import java.util.Base64
import java.util.UUID
import org.junit.Assert.*
import org.junit.Test

class StatusProfileTest {
    private fun key(seed: Byte): String = "ssh-ed25519 " + Base64.getEncoder().encodeToString(
        byteArrayOf(0, 0, 0, 11) + "ssh-ed25519".toByteArray(Charsets.US_ASCII) +
            byteArrayOf(0, 0, 0, 32) + ByteArray(32) { seed })
    private fun profile(scope: LinuxScope = LinuxScope.TERMUX, port: String = "8022", ready: Boolean = false) =
        StatusProfile(UUID.randomUUID(), requireNotNull(LocalStatusEndpoint.parse(scope, port, "astra", key(1))),
            key(2), ready)

    @Test fun roundTripAndPendingTransition() {
        val p = profile()
        val decoded = requireNotNull(StatusProfile.decode(LinuxScope.TERMUX, p.encode()))
        assertFalse(decoded.ready)
        assertEquals(p.id, decoded.id)
        assertEquals(p.encode(), decoded.encode())
        assertTrue(requireNotNull(StatusProfile.decode(LinuxScope.TERMUX, p.completed().encode())).ready)
    }

    @Test fun crossScopeAndMalformedMetadataRejected() {
        val p = profile()
        assertNull(StatusProfile.decode(LinuxScope.DEBIAN, p.encode()))
        assertNull(StatusProfile.decode(LinuxScope.TERMUX, p.encode() + "\n"))
        assertNull(StatusProfile.decode(LinuxScope.TERMUX, p.encode().replace("pending", "unknown")))
        assertNull(StatusProfile.decode(LinuxScope.TERMUX, p.encode().replace("8022", "22")))
        assertNull(StatusProfile.decode(LinuxScope.TERMUX, p.encode().replace(key(2), "private key")))
    }

    @Test fun vaultAadBindsEndpointAndProfileIdentity() {
        val p = profile()
        val changed = StatusProfile(p.id, requireNotNull(LocalStatusEndpoint.parse(
            LinuxScope.TERMUX, "8023", "astra", key(1))), p.publicKey, true)
        assertFalse(p.binding().aad().contentEquals(changed.binding().aad()))
        assertArrayEquals(p.binding().aad(), p.completed().binding().aad())
        assertFalse(p.binding().aad().contentEquals(profile().binding().aad()))
    }
}
