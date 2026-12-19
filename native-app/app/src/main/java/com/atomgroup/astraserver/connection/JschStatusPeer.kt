package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxStatus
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

/** Read-only pinned local status transport; no non-loopback peer. */
internal object JschStatusPeer {
    private const val HOST = "127.0.0.1"
    private const val ALIAS = "astra-status-peer"
    private const val COMMAND = "astra-status-v1"
    private val edPrefix = byteArrayOf(0, 0, 0, 11) + "ssh-ed25519".toByteArray(Charsets.US_ASCII) +
        byteArrayOf(0, 0, 0, 32)

    fun read(port: Int, user: String, pin: ByteArray, privateKey: ByteArray, scope: String): StatusResult {
        if (port !in 1024..65535 || !user.matches(Regex("[A-Za-z_][A-Za-z0-9_-]{0,31}")) ||
            pin.size != 51 || !pin.copyOfRange(0, edPrefix.size).contentEquals(edPrefix) ||
            privateKey.size !in 1..16384 || scope !in setOf("termux", "debian"))
            return StatusResult.Failure.INVALID_INPUT
        val pinned = pin.copyOf()
        val key = privateKey.copyOf()
        val jsch = JSch()
        var session: Session? = null
        var channel: ChannelExec? = null
        val stdout = CappedOutput(LinuxStatusDecoder.MAX_BYTES)
        val stderr = CappedOutput(1024)
        return DeadlineSocket(10_000).use { deadline ->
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
                    return@use StatusResult.Failure.PIN_MISMATCH
                val exec = peer.openChannel("exec") as ChannelExec
                channel = exec
                exec.setCommand(COMMAND)
                exec.setPty(false)
                exec.setAgentForwarding(false)
                exec.setXForwarding(false)
                exec.setInputStream(null)
                exec.setOutputStream(stdout, true)
                exec.setErrStream(stderr, true)
                exec.connect(deadline.remainingMs())
                while (!exec.isClosed) {
                    if (stdout.overflow || stderr.overflow) return@use StatusResult.Failure.OUTPUT_REJECTED
                    Thread.sleep(minOf(20, deadline.remainingMs()).toLong())
                }
                deadline.remainingMs()
                if (stdout.overflow || stderr.overflow || stderr.bytes().isNotEmpty())
                    return@use StatusResult.Failure.OUTPUT_REJECTED
                if (exec.exitStatus != 0) return@use StatusResult.Failure.COMMAND_FAILED
                try { StatusResult.Data(LinuxStatusDecoder.decode(stdout.bytes(), scope)) }
                catch (_: IllegalArgumentException) { StatusResult.Failure.INVALID_STATUS }
            } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
                StatusResult.Failure.CANCELLED
            } catch (_: JSchHostKeyException) {
                StatusResult.Failure.PIN_MISMATCH
            } catch (_: SocketTimeoutException) {
                StatusResult.Failure.DEADLINE_OR_CLOSED
            } catch (_: Exception) {
                if (stdout.overflow || stderr.overflow) StatusResult.Failure.OUTPUT_REJECTED
                else if (deadline.expired()) StatusResult.Failure.DEADLINE_OR_CLOSED
                else StatusResult.Failure.SESSION_FAILED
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
