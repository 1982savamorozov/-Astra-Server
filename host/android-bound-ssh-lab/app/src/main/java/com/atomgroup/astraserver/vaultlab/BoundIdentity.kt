package com.atomgroup.astraserver.vaultlab

import com.atomgroup.astraserver.sshlab.JschStatusPeer
import com.atomgroup.astraserver.sshlab.LabResult
import java.io.IOException
import java.security.GeneralSecurityException
import java.util.UUID

/** Lab only. One immutable binding supplies both vault AAD and transport parameters. */
internal class BoundIdentity(id: UUID, private val port: Int, hostPin: ByteArray) {
    private val pin = hostPin.copyOf()
    private val scope = "debian"
    private val user = "astra"
    init { require(port in 1024..65535) }
    val profile = VaultFormat.Profile(id, scope, "127.0.0.1", port, user, pin)
    fun read(store: VaultStore): LabResult? {
        // null is local credential unavailable; no transport attempt or fallback.
        val key = try { store.load(profile) }
        catch (_: GeneralSecurityException) { return null }
        catch (_: IOException) { return null }
        return try { JschStatusPeer.read(port, user, pin, key, scope) }
        finally { key.fill(0) }
    }
}
