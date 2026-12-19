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
    private val locks = ProfilePurpose.entries.associateWith { LinuxScope.entries.associateWith { Any() } }
    private fun lock(scope: LinuxScope, purpose: ProfilePurpose) = locks.getValue(purpose).getValue(scope)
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

    private fun prefs(context: Context, purpose: ProfilePurpose) =
        context.getSharedPreferences(if (purpose == ProfilePurpose.STATUS) "astra-local-status-v1"
            else "astra-local-management-v1", Context.MODE_PRIVATE)

    private fun loadLocked(context: Context, scope: LinuxScope, purpose: ProfilePurpose): StatusProfile? {
        val raw = prefs(context, purpose).getString(scope.wireName, null) ?: return null
        return StatusProfile.decode(scope, raw, purpose) ?: throw IOException("PROFILE_METADATA_INVALID")
    }

    fun load(context: Context, scope: LinuxScope, purpose: ProfilePurpose = ProfilePurpose.STATUS): StatusProfile? =
        synchronized(lock(scope, purpose)) { loadLocked(context, scope, purpose) }

    private fun save(context: Context, profile: StatusProfile) {
        if (!prefs(context, profile.purpose).edit().putString(profile.endpoint.scope.wireName, profile.encode()).commit())
            throw IOException("PROFILE_METADATA_WRITE_FAILED")
    }

    fun enroll(context: Context, endpoint: LocalStatusEndpoint, purpose: ProfilePurpose = ProfilePurpose.STATUS): StatusProfile =
        synchronized(lock(endpoint.scope, purpose)) {
        check(loadLocked(context, endpoint.scope, purpose) == null) { "PROFILE_EXISTS" }
        check(crypto)
        val pair = KeyPair.genKeyPair(JSch(), KeyPair.ED25519)
        val output = WipingOutput()
        try {
            val publicKey = "ssh-ed25519 " + Base64.getEncoder().encodeToString(pair.publicKeyBlob)
            val pending = StatusProfile(UUID.randomUUID(), endpoint, publicKey, false, purpose)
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
    fun delete(context: Context, scope: LinuxScope, purpose: ProfilePurpose = ProfilePurpose.STATUS) =
        synchronized(lock(scope, purpose)) {
        val profile = loadLocked(context, scope, purpose) ?: return@synchronized
        VaultStore(context).delete(profile.binding())
        if (!prefs(context, purpose).edit().remove(scope.wireName).commit())
            throw IOException("PROFILE_METADATA_DELETE_FAILED")
    }

    fun source(context: Context, profile: StatusProfile): AuthenticatedLinuxStatusSource {
        val app = context.applicationContext
        return AuthenticatedLinuxStatusSource { requested ->
            runInterruptible {
                synchronized(lock(requested, ProfilePurpose.STATUS)) {
                    check(profile.purpose == ProfilePurpose.STATUS && requested == profile.endpoint.scope && profile.ready) { "PROFILE_SCOPE_MISMATCH" }
                    val current = loadLocked(app, requested, ProfilePurpose.STATUS)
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

    /** No status key may invoke a management operation. No automatic retry. */
    suspend fun manage(context: Context, profile: StatusProfile, operation: ManagementOperation): ManagementReceipt =
        runInterruptible {
            val endpoint = profile.endpoint
            synchronized(lock(endpoint.scope, ProfilePurpose.MANAGEMENT)) {
                check(profile.purpose == ProfilePurpose.MANAGEMENT && profile.ready) { "MANAGEMENT_PROFILE_REQUIRED" }
                val current = loadLocked(context.applicationContext, endpoint.scope, ProfilePurpose.MANAGEMENT)
                check(current?.ready == true && current.encode() == profile.encode()) { "PROFILE_CHANGED" }
                check(crypto)
                val key = VaultStore(context.applicationContext).load(profile.binding())
                try {
                    JschStatusPeer.manage(endpoint.port, endpoint.user, endpoint.hostPin(), key, endpoint.scope, operation)
                } finally { key.fill(0) }
            }
        }
}
