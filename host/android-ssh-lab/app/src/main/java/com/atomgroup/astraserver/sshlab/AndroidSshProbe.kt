package com.atomgroup.astraserver.sshlab

import android.app.Activity
import android.app.Instrumentation
import android.os.Build
import android.os.Bundle
import com.jcraft.jsch.JSch
import java.io.File
import java.util.Base64

/** Disposable emulator fixture only; no configurable address or command. */
class AndroidSshProbe : Instrumentation() {
    private var port = 0
    private var phase = "INIT"
    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        port = arguments?.getString("port")?.toIntOrNull() ?: 0
        start()
    }
    private fun bounded(file: File, max: Int): ByteArray {
        val buf = ByteArray(max + 1)
        try {
            var n = 0
            file.inputStream().use { input ->
                while (n < buf.size) {
                    val read = input.read(buf, n, buf.size - n)
                    if (read < 0) break
                    check(read > 0)
                    n += read
                }
            }
            check(n in 1..max)
            return buf.copyOf(n)
        } finally { buf.fill(0) }
    }
    override fun onStart() {
        val result = Bundle()
        try {
            check(port in 1024..65535)
            val directory = targetContext.filesDir
            JSch.setConfig("ssh-ed25519", "com.jcraft.jsch.bc.SignatureEd25519")
            JSch.setConfig("xdh", "com.jcraft.jsch.bc.XDH")
            fun pin(name: String): ByteArray {
                val parts = bounded(File(directory, name + ".pub"), 1024)
                    .toString(Charsets.US_ASCII).trim().split(Regex("\\s+"))
                check(parts.size >= 2 && parts[0] == "ssh-ed25519")
                return Base64.getDecoder().decode(parts[1])
            }
            val correctPin = pin("host")
            fun read(name: String, hostPin: ByteArray = correctPin, scope: String = "debian"): LabResult {
                val key = bounded(File(directory, name), 16384)
                return try { JschStatusPeer.read(port, "astra", hostPin, key, scope) }
                finally { key.fill(0) }
            }
            fun failure(name: String, expected: LabResult.Failure) {
                phase = name.uppercase()
                val observed = read(name)
                check(observed == expected)
            }
            phase = "VALID"
            val good = read("good")
            check(good is LabResult.Data && good.status.scope == "debian" && good.status.uptimeSeconds != null)
            phase = "WRONG_PIN"
            check(read("good", pin("wrong_host")) == LabResult.Failure.PIN_MISMATCH)
            failure("wrong_key", LabResult.Failure.SESSION_FAILED)
            phase = "WRONG_SCOPE"
            check(read("good", scope = "termux") == LabResult.Failure.INVALID_STATUS)
            failure("stdout", LabResult.Failure.OUTPUT_REJECTED)
            failure("stderr", LabResult.Failure.OUTPUT_REJECTED)
            failure("invalid", LabResult.Failure.INVALID_STATUS)
            failure("exit", LabResult.Failure.COMMAND_FAILED)
            val started = System.nanoTime()
            failure("timeout", LabResult.Failure.DEADLINE_OR_CLOSED)
            phase = "TIMEOUT_DURATION"
            check((System.nanoTime() - started) / 1_000_000 in 8000..15000)
            result.putString("stream", "\nASTRA_ANDROID_SSH_PASS api=" + Build.VERSION.SDK_INT + " checks=9\n")
            finish(Activity.RESULT_OK, result)
        } catch (error: Exception) {
            result.putString("stream", "\nASTRA_ANDROID_SSH_FAIL phase=" + phase
                + " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        } catch (error: LinkageError) {
            result.putString("stream", "\nASTRA_ANDROID_SSH_FAIL phase=" + phase
                + " class=" + error.javaClass.simpleName + "\n")
            finish(Activity.RESULT_CANCELED, result)
        }
    }
}
