package com.atomgroup.astraserver

import java.util.Base64

/**
 * Local status endpoint, not a credential and not proof of peer identity.
 * The reviewed Vault/SSH adapter must still validate and authenticate the binding.
 */
internal class LocalStatusEndpoint private constructor(
    val scope: LinuxScope,
    val port: Int,
    val user: String,
    private val pin: ByteArray,
) {
    val host: String get() = "127.0.0.1"

    fun hostPin(): ByteArray = pin.copyOf()

    companion object {
        private val portPattern = Regex("[0-9]{1,5}")
        private val userPattern = Regex("[A-Za-z_][A-Za-z0-9_-]{0,31}")
        private val pinPattern = Regex("ssh-ed25519[ \\t]+([A-Za-z0-9+/]{68})")
        private val prefix = byteArrayOf(0, 0, 0, 11) +
            "ssh-ed25519".toByteArray(Charsets.US_ASCII) + byteArrayOf(0, 0, 0, 32)

        /** Parse a bounded single public-key record; never accept passwords or private keys. */
        fun parse(scope: LinuxScope, portText: String, user: String, publicKey: String): LocalStatusEndpoint? {
            if (!portPattern.matches(portText) || !userPattern.matches(user) || publicKey.length > 128) return null
            val port = portText.toIntOrNull()?.takeIf { it in 1024..65535 } ?: return null
            val match = pinPattern.matchEntire(publicKey.trim(' ', '\t', '\r', '\n')) ?: return null
            val pin = try { Base64.getDecoder().decode(match.groupValues[1]) }
                catch (_: IllegalArgumentException) { return null }
            if (pin.size != 51 || !pin.copyOfRange(0, prefix.size).contentEquals(prefix)) return null
            return LocalStatusEndpoint(scope, port, user, pin)
        }
    }
}
