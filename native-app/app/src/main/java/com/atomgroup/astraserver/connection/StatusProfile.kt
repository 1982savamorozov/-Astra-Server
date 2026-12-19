package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import java.util.Base64
import java.util.UUID

/** Public metadata only. The vault authenticates the immutable endpoint as AAD. */
internal class StatusProfile(
    val id: UUID,
    val endpoint: LocalStatusEndpoint,
    val publicKey: String,
    val ready: Boolean,
) {
    fun binding() = VaultFormat.Profile(id, endpoint.scope.wireName, endpoint.host,
        endpoint.port, endpoint.user, endpoint.hostPin())

    fun encode(): String = listOf("1", if (ready) "ready" else "pending", id.toString(),
        endpoint.scope.wireName, endpoint.port.toString(), endpoint.user,
        Base64.getEncoder().encodeToString(endpoint.hostPin()), publicKey).joinToString("\n")

    fun completed() = StatusProfile(id, endpoint, publicKey, true)

    companion object {
        fun decode(scope: LinuxScope, value: String): StatusProfile? {
            if (value.length > 512) return null
            val parts = value.split('\n')
            if (parts.size != 8 || parts[0] != "1" || parts[1] !in setOf("ready", "pending") ||
                parts[3] != scope.wireName) return null
            val id = try { UUID.fromString(parts[2]) } catch (_: IllegalArgumentException) { return null }
            if (id.toString() != parts[2]) return null
            val endpoint = LocalStatusEndpoint.parse(scope, parts[4], parts[5], "ssh-ed25519 " + parts[6])
                ?: return null
            if (LocalStatusEndpoint.parse(scope, parts[4], parts[5], parts[7]) == null) return null
            val result = StatusProfile(id, endpoint, parts[7], parts[1] == "ready")
            return result.takeIf { it.encode() == value }
        }
    }
}
