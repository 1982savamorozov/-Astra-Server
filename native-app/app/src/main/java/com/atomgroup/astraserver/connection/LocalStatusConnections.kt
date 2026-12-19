package com.atomgroup.astraserver.connection

import android.content.Context
import com.atomgroup.astraserver.AuthenticatedLinuxStatusSource
import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import com.jcraft.jsch.JSch
import com.jcraft.jsch.KeyPair
import kotlinx.coroutines.runInterruptible
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.util.Base64
import java.util.UUID

/**
 * Single-process manager. Public metadata is reserved before immutable vault enrollment.
 * A failed/interrupted enrollment remains pending until explicit local deletion.
 * No private key leaves the app; only the generated public key may be copied by the operator.
 */
internal object LocalStatusConnections {
    private val lock = Any()
    private val crypto by lazy {
        // Same Android Ed25519/XDH implementations as the accepted bound SSH probe.
        JSch.setConfig("ssh-ed25519", "com.jcraft.jsch.bc.SignatureEd25519")
        JSch.setConfig("xdh", "com.jcraft.jsch.bc.XDH")
        JSch.setConfig("keypairgen.eddsa", "com.jcraft.jsch.bc.KeyPairGenEdDSA")
        true
    }
    private class WipingOutput : ByteArrayOutputStream(2048) {
        fun wipe() { buf.fill(0); reset() }
    }

    private fun prefs(context: Context) =
        context.getSharedPreferences("astra-local-status-v1", Context.MODE_PRIVATE)

    private fun loadLocked(context: Context, scope: LinuxScope): StatusProfile? {
        val raw = prefs(context).getString(scope.wireName, null) ?: return null
        return StatusProfile.decode(scope, raw) ?: throw IOException("PROFILE_METADATA_INVALID")
    }

    fun load(context: Context, scope: LinuxScope): StatusProfile? =
        synchronized(lock) { loadLocked(context, scope) }

    private fun save(context: Context, profile: StatusProfile) {
        if (!prefs(context).edit().putString(profile.endpoint.scope.wireName, profile.encode()).commit())
            throw IOException("PROFILE_METADATA_WRITE_FAILED")
    }

    fun enroll(context: Context, endpoint: LocalStatusEndpoint): StatusProfile = synchronized(lock) {
        check(loadLocked(context, endpoint.scope) == null) { "PROFILE_EXISTS" }
        check(crypto)
        val pair = KeyPair.genKeyPair(JSch(), KeyPair.ED25519)
        val output = WipingOutput()
        try {
            val publicKey = "ssh-ed25519 " + Base64.getEncoder().encodeToString(pair.publicKeyBlob)
            val pending = StatusProfile(UUID.randomUUID(), endpoint, publicKey, false)
            pair.writeOpenSSHv1PrivateKey(output, null)
            val secret = output.toByteArray()
            try {
                check(secret.size in 1..VaultFormat.MAX_SECRET)
                save(context, pending)
                VaultStore(context).enroll(pending.binding(), secret)
                val completed = pending.completed()
                save(context, completed)
                completed
            } finally { secret.fill(0) }
        } finally { output.wipe(); pair.dispose() }
    }

    /** Local deletion is not server-side revocation. Keep pending metadata on failure. */
    fun delete(context: Context, scope: LinuxScope) = synchronized(lock) {
        val profile = loadLocked(context, scope) ?: return@synchronized
        VaultStore(context).delete(profile.binding())
        if (!prefs(context).edit().remove(scope.wireName).commit())
            throw IOException("PROFILE_METADATA_DELETE_FAILED")
    }

    fun source(context: Context, profile: StatusProfile): AuthenticatedLinuxStatusSource {
        val app = context.applicationContext
        return AuthenticatedLinuxStatusSource { requested ->
            runInterruptible {
                synchronized(lock) {
                    check(requested == profile.endpoint.scope && profile.ready) { "PROFILE_SCOPE_MISMATCH" }
                    val current = loadLocked(app, requested)
                    check(current?.ready == true && current.encode() == profile.encode()) { "PROFILE_CHANGED" }
                    check(crypto)
                    val endpoint = profile.endpoint
                    val key = VaultStore(app).load(profile.binding())
                    try {
                        when (val result = JschStatusPeer.read(endpoint.port, endpoint.user,
                            endpoint.hostPin(), key, requested.wireName)) {
                            is StatusResult.Data -> result.status
                            is StatusResult.Failure -> throw IOException("STATUS_READ_FAILED")
                        }
                    } finally { key.fill(0) }
                }
            }
        }
    }
}
