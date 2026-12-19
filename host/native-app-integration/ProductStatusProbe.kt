package com.atomgroup.astraserver.connection

import android.app.Activity
import android.app.Instrumentation
import android.os.Build
import android.os.Bundle
import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import com.atomgroup.astraserver.LinuxStatus
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import java.io.File
import java.util.Base64

/** Runs in the native application's target process, not in the old SSH lab. */
class ProductStatusProbe : Instrumentation() {
    private var mode = ""
    private var port = 0
    private var step = "INIT"
    private var checks = 0

    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        mode = arguments?.getString("phase") ?: ""
        port = arguments?.getString("port")?.toIntOrNull() ?: 0
        start()
    }
    private fun expect(name: String, assertion: () -> Boolean) {
        step = name
        check(assertion())
        checks++
    }
    private fun read(profile: StatusProfile, scope: LinuxScope = profile.endpoint.scope): LinuxStatus =
        runBlocking(Dispatchers.IO) {
            LocalStatusConnections.source(targetContext, profile).read(scope)
        }

    override fun onStart() {
        val result = Bundle()
        try {
            check(targetContext.packageName == "com.atomgroup.astraserver")
            check(port in 1024..65535)
            val directory = targetContext.filesDir
            val host = File(directory, "host.pub")
            check(host.length() in 1..128)
            val pin = host.readText(Charsets.US_ASCII).trim()
            fun endpoint(scope: LinuxScope) = requireNotNull(LocalStatusEndpoint.parse(scope, port.toString(), "astra", pin))
            fun stored(scope: LinuxScope) = requireNotNull(LocalStatusConnections.load(targetContext, scope))
            val store = VaultStore(targetContext)
            when (mode) {
                "enroll" -> {
                    step = "ENROLL_DEBIAN"
                    val a = LocalStatusConnections.enroll(targetContext, endpoint(LinuxScope.DEBIAN))
                    expect("DEBIAN_READY") { a.ready && stored(LinuxScope.DEBIAN).encode() == a.encode() }
                    step = "ENROLL_TERMUX"
                    val b = LocalStatusConnections.enroll(targetContext, endpoint(LinuxScope.TERMUX))
                    expect("TERMUX_READY") { b.ready && stored(LinuxScope.TERMUX).encode() == b.encode() }
                    expect("IDENTITY_ISOLATION") { a.id != b.id && a.publicKey != b.publicKey }
                    expect("NO_OVERWRITE") { runCatching { LocalStatusConnections.enroll(targetContext, endpoint(LinuxScope.DEBIAN)) }.isFailure }
                    expect("ENCRYPTED_STORAGE") {
                        listOf(a,b).all { p ->
                            val secret = store.load(p.binding())
                            try {
                                val blob = store.file(p.binding()).toFile().readBytes()
                                blob.size == secret.size + 32 &&
                                    !blob.toString(Charsets.ISO_8859_1).contains("BEGIN OPENSSH PRIVATE KEY") &&
                                    !blob.toString(Charsets.ISO_8859_1).contains(secret.toString(Charsets.ISO_8859_1))
                            } finally { secret.fill(0) }
                        }
                    }
                    File(directory, "a.pub").writeText(a.publicKey + "\n", Charsets.US_ASCII)
                    File(directory, "b.pub").writeText(b.publicKey + "\n", Charsets.US_ASCII)
                }
                "connect" -> {
                    val a = stored(LinuxScope.DEBIAN)
                    val b = stored(LinuxScope.TERMUX)
                    expect("DEBIAN_REAL_STATUS") {
                        val v = read(a)
                        v.scope == "debian" && v.uptimeSeconds != null && v.memoryTotalBytes != null && v.rootTotalBytes != null
                    }
                    expect("TERMUX_REAL_STATUS") {
                        val v = read(b)
                        v.scope == "termux" && v.uptimeSeconds != null && v.memoryTotalBytes != null && v.rootTotalBytes != null
                    }
                    expect("CROSS_SCOPE_REJECTED") { runCatching { read(a, LinuxScope.TERMUX) }.isFailure }
                    val changed = a.endpoint.hostPin().also { it[50] = (it[50].toInt() xor 1).toByte() }
                    val other = requireNotNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, port.toString(),
                        "astra", "ssh-ed25519 " + Base64.getEncoder().encodeToString(changed)))
                    val wrongBinding = StatusProfile(a.id, other, a.publicKey, true)
                    expect("VAULT_BINDING_REJECTED") { runCatching { store.load(wrongBinding.binding()).fill(0) }.isFailure }
                    expect("WRONG_SERVER_PIN_REJECTED") {
                        val secret = store.load(a.binding())
                        try { JschStatusPeer.read(port, "astra", changed, secret, "debian") !is StatusResult.Data }
                        finally { secret.fill(0) }
                    }
                }
                "revoked" -> {
                    val a = stored(LinuxScope.DEBIAN)
                    val b = stored(LinuxScope.TERMUX)
                    expect("REMOTE_REVOKE_DEBIAN") { runCatching { read(a) }.isFailure }
                    expect("TERMUX_CONTROL") { read(b).scope == "termux" }
                    val stale = store.file(b.binding()).toFile().readBytes()
                    step = "DELETE_TERMUX"
                    LocalStatusConnections.delete(targetContext, LinuxScope.TERMUX)
                    expect("LOCAL_DELETE") {
                        LocalStatusConnections.load(targetContext, LinuxScope.TERMUX) == null &&
                            !VaultStore.keys().containsAlias(VaultStore.alias(b.binding())) &&
                            !store.file(b.binding()).toFile().exists()
                    }
                    expect("STALE_SOURCE_REJECTED") { runCatching { read(b) }.isFailure }
                    expect("CIPHERTEXT_REPLAY_REJECTED") {
                        val file = store.file(b.binding()).toFile()
                        try {
                            file.writeBytes(stale)
                            runCatching { store.load(b.binding()).fill(0) }.isFailure
                        } finally { check(file.delete()) }
                    }
                    step = "DELETE_DEBIAN"
                    LocalStatusConnections.delete(targetContext, LinuxScope.DEBIAN)
                    expect("ALL_LOCAL_KEYS_REMOVED") {
                        LocalStatusConnections.load(targetContext, LinuxScope.DEBIAN) == null &&
                            store.root.toFile().list()?.isEmpty() == true &&
                            !VaultStore.keys().containsAlias(VaultStore.alias(a.binding()))
                    }
                }
                else -> error("INVALID_PHASE")
            }
            check(checks == if (mode == "revoked") 6 else 5)
            result.putString("stream", "\nASTRA_PRODUCT_SSH_PASS api=" + Build.VERSION.SDK_INT +
                " phase=" + mode + " checks=" + checks + "\n")
            finish(Activity.RESULT_OK, result)
        } catch (error: Exception) {
            result.putString("stream", "\nASTRA_PRODUCT_SSH_FAIL step=" + step +
                " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        } catch (error: LinkageError) {
            result.putString("stream", "\nASTRA_PRODUCT_SSH_FAIL step=" + step +
                " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        }
    }
}
