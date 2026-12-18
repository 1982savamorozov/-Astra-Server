package com.atomgroup.astraserver.vaultlab

import android.app.Activity
import android.app.Instrumentation
import android.os.Build
import android.os.Bundle
import com.atomgroup.astraserver.sshlab.LabResult
import com.jcraft.jsch.JSch
import com.jcraft.jsch.KeyPair
import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardOpenOption
import java.util.Base64
import java.util.UUID

/** Disposable integration only; no real endpoints, persistent plaintext, or arbitrary commands. */
class BoundSshProbe : Instrumentation() {
    private var mode = ""
    private var port = 0
    private var phase = "INIT"
    private var checks = 0

    private class WipingOutput : ByteArrayOutputStream(2048) {
        fun wipe() { buf.fill(0); reset() }
    }
    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        mode = arguments?.getString("phase") ?: ""
        port = arguments?.getString("port")?.toIntOrNull() ?: 0
        start()
    }
    private fun requireCheck(ok: Boolean) {
        check(ok)
        checks++
    }
    private fun contains(data: ByteArray, value: ByteArray): Boolean {
        if (value.isEmpty() || value.size > data.size) return false
        for (i in 0..data.size-value.size) {
            var match = true
            for (j in value.indices) if (data[i+j] != value[j]) { match = false; break }
            if (match) return true
        }
        return false
    }
    private fun enroll(store: VaultStore, id: BoundIdentity, publicFile: File): ByteArray {
        val pair = KeyPair.genKeyPair(JSch(), KeyPair.ED25519)
        val out = WipingOutput()
        try {
            val publicBlob = pair.publicKeyBlob.copyOf()
            pair.writeOpenSSHv1PrivateKey(out, null)
            val secret = out.toByteArray()
            try {
                check(secret.size in 1..VaultFormat.MAX_SECRET)
                store.enroll(id.profile, secret)
                val envelope = Files.readAllBytes(store.file(id.profile))
                requireCheck(envelope.size == secret.size + 32 &&
                    !contains(envelope, secret) &&
                    !contains(envelope, "-----BEGIN OPENSSH PRIVATE KEY-----".toByteArray(Charsets.US_ASCII)))
                val publicLine = "ssh-ed25519 " + Base64.getEncoder().encodeToString(publicBlob) + "\n"
                Files.write(publicFile.toPath(), publicLine.toByteArray(Charsets.US_ASCII),
                    StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE)
                return publicBlob
            } finally { secret.fill(0) }
        } finally { out.wipe(); pair.dispose() }
    }
    private fun success(value: LabResult?): Boolean =
        value is LabResult.Data && value.status.scope == "debian" && value.status.uptimeSeconds != null

    override fun onStart() {
        val result = Bundle()
        try {
            check(port in 1024..65535)
            JSch.setConfig("ssh-ed25519", "com.jcraft.jsch.bc.SignatureEd25519")
            JSch.setConfig("xdh", "com.jcraft.jsch.bc.XDH")
            JSch.setConfig("keypairgen.eddsa", "com.jcraft.jsch.bc.KeyPairGenEdDSA")
            val directory = targetContext.filesDir
            val hostFile = File(directory, "host.pub")
            check(hostFile.length() in 1..256)
            val hostLine = hostFile.readText(Charsets.US_ASCII).trim().split(' ')
            check(hostLine.size == 2 && hostLine[0] == "ssh-ed25519")
            val pin = Base64.getDecoder().decode(hostLine[1])
            val store = VaultStore(targetContext)
            val a = BoundIdentity(UUID.fromString("5b07bef0-59be-43fa-9235-1ee3c1f53001"), port, pin)
            val b = BoundIdentity(UUID.fromString("5b07bef0-59be-43fa-9235-1ee3c1f53002"), port, pin)
            when (mode) {
                "enroll" -> {
                    phase = "ENROLL_A"
                    val pubA = enroll(store, a, File(directory, "a.pub"))
                    phase = "ENROLL_B"
                    val pubB = enroll(store, b, File(directory, "b.pub"))
                    requireCheck(!pubA.contentEquals(pubB))
                    phase = "INVENTORY"
                    requireCheck(directory.list()?.toSet() == setOf("host.pub", "a.pub", "b.pub") &&
                        store.root.toFile().list()?.toSet() == setOf(a.profile.id.toString()+".enc", b.profile.id.toString()+".enc"))
                }
                "connect" -> {
                    phase = "CONNECT_A"
                    requireCheck(success(a.read(store)))
                    phase = "CONNECT_B"
                    requireCheck(success(b.read(store)))
                    phase = "WRONG_BINDING"
                    val changed = pin.copyOf(); changed[50] = (changed[50].toInt() xor 1).toByte()
                    val mismatch = BoundIdentity(a.profile.id, port, changed)
                    requireCheck(mismatch.read(store) == null)
                }
                "revoked" -> {
                    phase = "REMOTE_REVOKED_A"
                    requireCheck(a.read(store) == LabResult.Failure.SESSION_FAILED)
                    phase = "CONTROL_B"
                    requireCheck(success(b.read(store)))
                    phase = "LOCAL_DELETE_B"
                    val stale = Files.readAllBytes(store.file(b.profile))
                    store.delete(b.profile)
                    requireCheck(b.read(store) == null)
                    phase = "STALE_RESTORE"
                    Files.write(store.file(b.profile), stale, StandardOpenOption.CREATE_NEW)
                    requireCheck(b.read(store) == null)
                    phase = "CLEANUP"
                    store.delete(b.profile)
                    store.delete(a.profile)
                    requireCheck(store.root.toFile().list()?.isEmpty() == true &&
                        !VaultStore.keys().containsAlias(VaultStore.alias(a.profile)) &&
                        !VaultStore.keys().containsAlias(VaultStore.alias(b.profile)))
                }
                else -> error("INVALID_PHASE")
            }
            val expected = when (mode) { "enroll" -> 4; "connect" -> 3; "revoked" -> 5; else -> 0 }
            check(checks == expected)
            result.putString("stream", "\nASTRA_BOUND_SSH_PASS api=" + Build.VERSION.SDK_INT +
                " phase=" + mode + " checks=" + checks + "\n")
            finish(Activity.RESULT_OK, result)
        } catch (error: Exception) {
            result.putString("stream", "\nASTRA_BOUND_SSH_FAIL phase=" + phase +
                " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        } catch (error: LinkageError) {
            result.putString("stream", "\nASTRA_BOUND_SSH_FAIL phase=" + phase +
                " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        }
    }
}
