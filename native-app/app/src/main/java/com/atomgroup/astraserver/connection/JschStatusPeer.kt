package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxStatus
import com.atomgroup.astraserver.LinuxScope
import java.io.IOException
import com.atomgroup.astraserver.LinuxStatusDecoder
import com.jcraft.jsch.ChannelExec
import com.jcraft.jsch.JSch
import com.jcraft.jsch.JSchHostKeyException
import com.jcraft.jsch.Session
import com.jcraft.jsch.SocketFactory
import java.io.ByteArrayInputStream
import java.net.Socket
import java.net.SocketTimeoutException
import java.security.MessageDigest
import java.util.Base64

internal sealed interface StatusResult {
    data class Data(val status: LinuxStatus) : StatusResult
    enum class Failure : StatusResult { INVALID_INPUT, SESSION_FAILED, PIN_MISMATCH, DEADLINE_OR_CLOSED,
        OUTPUT_REJECTED, COMMAND_FAILED, INVALID_STATUS, CANCELLED }
}

/** Pinned local SSH transport; public entry points are typed status and management only. */
internal object JschStatusPeer {
    private const val HOST = "127.0.0.1"
    private const val ALIAS = "astra-status-peer"
    private const val COMMAND = "astra-status-v1"
    private val edPrefix = byteArrayOf(0, 0, 0, 11) + "ssh-ed25519".toByteArray(Charsets.US_ASCII) +
        byteArrayOf(0, 0, 0, 32)

    private sealed interface Exchange {
        data class Bytes(val bytes: ByteArray) : Exchange
        data class Failed(val reason: StatusResult.Failure) : Exchange
    }

    fun read(port: Int, user: String, pin: ByteArray, privateKey: ByteArray, scope: String): StatusResult =
        when (val result = exchange(port, user, pin, privateKey, scope, COMMAND, LinuxStatusDecoder.MAX_BYTES, 10_000)) {
            is Exchange.Failed -> result.reason
            is Exchange.Bytes -> try { StatusResult.Data(LinuxStatusDecoder.decode(result.bytes, scope)) }
                catch (_: IllegalArgumentException) { StatusResult.Failure.INVALID_STATUS }
        }

    fun manage(port: Int, user: String, pin: ByteArray, privateKey: ByteArray, scope: LinuxScope,
        operation: ManagementOperation): ManagementReceipt {
        return when (val result = exchange(port, user, pin, privateKey, scope.wireName,
            operation.command(scope), ManagementReceipt.MAX_BYTES, operation.budgetMillis)) {
            is Exchange.Failed -> throw IOException("MANAGEMENT_OUTCOME_UNKNOWN")
            is Exchange.Bytes -> ManagementReceipt.decode(scope, operation, result.bytes)
        }
    }

    private fun exchange(port: Int, user: String, pin: ByteArray, privateKey: ByteArray, scope: String,
        command: String, limit: Int, budget: Long): Exchange {
        if (port !in 1024..65535 || !user.matches(Regex("[A-Za-z_][A-Za-z0-9_-]{0,31}")) ||
            pin.size != 51 || !pin.copyOfRange(0, edPrefix.size).contentEquals(edPrefix) ||
            privateKey.size !in 1..16384 || scope !in setOf("termux", "debian"))
            return Exchange.Failed(StatusResult.Failure.INVALID_INPUT)
        val pinned = pin.copyOf()
        val key = privateKey.copyOf()
        val jsch = JSch()
        var session: Session? = null
        var channel: ChannelExec? = null
        val stdout = CappedOutput(limit)
        val stderr = CappedOutput(1024)
        return DeadlineSocket(budget).use { deadline ->
            try {
                jsch.setKnownHosts(ByteArrayInputStream(
                    (ALIAS + " ssh-ed25519 " + Base64.getEncoder().encodeToString(pinned) + "\n")
                        .toByteArray(Charsets.US_ASCII)))
                jsch.addIdentity("astra-local-status", key, null, null)
                val peer = jsch.getSession(user, HOST, port)
                session = peer
                peer.setHostKeyAlias(ALIAS)
                peer.setDaemonThread(true)
                mapOf(
                    "StrictHostKeyChecking" to "yes",
                    "server_host_key" to "ssh-ed25519",
                    "PreferredAuthentications" to "publickey",
                    "PubkeyAcceptedAlgorithms" to "ssh-ed25519",
                    "enable_auth_none" to "no",
                    "try_additional_pubkey_algorithms" to "no",
                    "enable_strict_kex" to "yes",
                    "require_strict_kex" to "yes",
                    "kex" to "curve25519-sha256,ecdh-sha2-nistp256",
                    "cipher.c2s" to "aes128-ctr",
                    "cipher.s2c" to "aes128-ctr",
                    "mac.c2s" to "hmac-sha2-256-etm@openssh.com",
                    "mac.s2c" to "hmac-sha2-256-etm@openssh.com",
                    "compression.c2s" to "none",
                    "compression.s2c" to "none",
                    "MaxAuthTries" to "1"
                ).forEach { (name, value) -> peer.setConfig(name, value) }
                peer.setSocketFactory(object : SocketFactory {
                    override fun createSocket(host: String, port: Int) = deadline.connect(host, port)
                    override fun getInputStream(socket: Socket) = socket.getInputStream()
                    override fun getOutputStream(socket: Socket) = socket.getOutputStream()
                })
                peer.connect(deadline.remainingMs())
                // Strict known_hosts already checked before auth; recheck before opening any channel.
                if (!MessageDigest.isEqual(pinned, Base64.getDecoder().decode(peer.hostKey.key)))
                    return@use Exchange.Failed(StatusResult.Failure.PIN_MISMATCH)
                val exec = peer.openChannel("exec") as ChannelExec
                channel = exec
                exec.setCommand(command)
                exec.setPty(false)
                exec.setAgentForwarding(false)
                exec.setXForwarding(false)
                exec.setInputStream(null)
                exec.setOutputStream(stdout, true)
                exec.setErrStream(stderr, true)
                exec.connect(deadline.remainingMs())
                while (!exec.isClosed) {
                    if (stdout.overflow || stderr.overflow) return@use Exchange.Failed(StatusResult.Failure.OUTPUT_REJECTED)
                    Thread.sleep(minOf(20, deadline.remainingMs()).toLong())
                }
                deadline.remainingMs()
                if (stdout.overflow || stderr.overflow || stderr.bytes().isNotEmpty())
                    return@use Exchange.Failed(StatusResult.Failure.OUTPUT_REJECTED)
                if (exec.exitStatus != 0) return@use Exchange.Failed(StatusResult.Failure.COMMAND_FAILED)
                Exchange.Bytes(stdout.bytes())
            } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
                Exchange.Failed(StatusResult.Failure.CANCELLED)
            } catch (_: JSchHostKeyException) {
                Exchange.Failed(StatusResult.Failure.PIN_MISMATCH)
            } catch (_: SocketTimeoutException) {
                Exchange.Failed(StatusResult.Failure.DEADLINE_OR_CLOSED)
            } catch (_: Exception) {
                if (stdout.overflow || stderr.overflow) Exchange.Failed(StatusResult.Failure.OUTPUT_REJECTED)
                else if (deadline.expired()) Exchange.Failed(StatusResult.Failure.DEADLINE_OR_CLOSED)
                else Exchange.Failed(StatusResult.Failure.SESSION_FAILED)
            } finally {
                // Close I/O first; do not allow cleanup exceptions to return raw peer/key information.
                runCatching { deadline.socket.close() }
                runCatching { channel?.disconnect() }
                runCatching { session?.disconnect() }
                runCatching { jsch.removeAllIdentity() }
                key.fill(0)
            }
        }
    }
}
