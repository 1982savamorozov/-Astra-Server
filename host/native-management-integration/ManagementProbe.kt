package com.atomgroup.astraserver.connection

import android.app.Activity
import android.app.Instrumentation
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import java.io.File

/** Product-process test runner. It uses the actual app Vault, JSch transport and typed API. */
class ManagementProbe : Instrumentation() {
    private var phase = ""
    private var port = 0
    private var step = "INIT"
    private var checks = 0
    private val receipts = mutableListOf<String>()

    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        phase = arguments?.getString("phase") ?: ""
        port = arguments?.getString("port")?.toIntOrNull() ?: 0
        start()
    }

    private fun expect(name: String, assertion: () -> Boolean) {
        step = name
        check(assertion()) { name }
        checks++
        receipts += name
    }

    private fun profile(scope: LinuxScope, purpose: ProfilePurpose) =
        requireNotNull(LocalStatusConnections.load(targetContext, scope, purpose))

    private fun manage(profile: StatusProfile, operation: ManagementOperation) =
        runBlocking(Dispatchers.IO) {
            LocalStatusConnections.manage(targetContext, profile, operation).lines
        }

    private fun direct(profile: StatusProfile, user: String, scope: LinuxScope) {
        val key = VaultStore(targetContext).load(profile.binding())
        try {
            JschStatusPeer.manage(port, user, profile.endpoint.hostPin(), key, scope,
                ManagementOperation.SERVICES)
        } finally {
            key.fill(0)
        }
    }

    private fun endpoint(scope: LinuxScope): LocalStatusEndpoint {
        val user = if (scope == LinuxScope.TERMUX) "astra-termux" else "astra-debian"
        val pin = File(targetContext.filesDir, "host.pub").readText(Charsets.US_ASCII).trim()
        return requireNotNull(LocalStatusEndpoint.parse(scope, port.toString(), user, pin))
    }

    private fun runPhase() {
        check(targetContext.packageName == "com.atomgroup.astraserver")
        check(port in 1024..65535)
        when (phase) {
            "enroll" -> {
                for (scope in listOf(LinuxScope.TERMUX, LinuxScope.DEBIAN)) {
                    val status = LocalStatusConnections.enroll(targetContext, endpoint(scope), ProfilePurpose.STATUS)
                    val admin = LocalStatusConnections.enroll(targetContext, endpoint(scope), ProfilePurpose.MANAGEMENT)
                    expect("${scope.wireName}_PROFILES_READY") {
                        status.ready && admin.ready && status.id != admin.id &&
                            status.publicKey != admin.publicKey && status.purpose == ProfilePurpose.STATUS &&
                            admin.purpose == ProfilePurpose.MANAGEMENT
                    }
                    expect("${scope.wireName}_PREFERENCES_ISOLATED") {
                        LocalStatusConnections.load(targetContext, scope, ProfilePurpose.STATUS)?.encode() == status.encode() &&
                            LocalStatusConnections.load(targetContext, scope, ProfilePurpose.MANAGEMENT)?.encode() == admin.encode()
                    }
                    val statusSecret = VaultStore(targetContext).load(status.binding())
                    val adminSecret = VaultStore(targetContext).load(admin.binding())
                    try {
                        expect("${scope.wireName}_PRIVATE_KEYS_DISTINCT") { !statusSecret.contentEquals(adminSecret) }
                    } finally {
                        statusSecret.fill(0)
                        adminSecret.fill(0)
                    }
                    File(targetContext.filesDir, "${scope.wireName}-management.pub")
                        .writeText(admin.publicKey + "\n", Charsets.US_ASCII)
                    File(targetContext.filesDir, "${scope.wireName}-status.pub")
                        .writeText(status.publicKey + "\n", Charsets.US_ASCII)
                    expect("${scope.wireName}_STATUS_API_CANNOT_MANAGE") {
                        runCatching {
                            runBlocking(Dispatchers.IO) {
                                LocalStatusConnections.manage(targetContext, status, ManagementOperation.SERVICES)
                            }
                        }.isFailure
                    }
                }
            }
            "operations" -> {
                for (scope in listOf(LinuxScope.TERMUX, LinuxScope.DEBIAN)) {
                    val p = profile(scope, ProfilePurpose.MANAGEMENT)
                    expect("${scope.wireName}_SERVICES") {
                        manage(p, ManagementOperation.SERVICES) ==
                            listOf("watchdog RUNNING", "backup RUNNING")
                    }
                    val cases = listOf(
                        ManagementOperation.START_WATCHDOG to "REQUEST_COMPLETED RUNNING",
                        ManagementOperation.STOP_WATCHDOG to "REQUEST_COMPLETED STOPPED",
                        ManagementOperation.RESTART_WATCHDOG to "REQUEST_COMPLETED RUNNING",
                        ManagementOperation.START_BACKUP to "REQUEST_COMPLETED RUNNING",
                        ManagementOperation.STOP_BACKUP to "REQUEST_COMPLETED STOPPED",
                        ManagementOperation.RESTART_BACKUP to "REQUEST_COMPLETED RUNNING",
                    )
                    for ((operation, expected) in cases) {
                        expect("${scope.wireName}_${operation.wire.uppercase().replace('-', '_')}") {
                            manage(p, operation) == listOf(expected)
                        }
                    }
                    expect("${scope.wireName}_WATCHDOG_LOGS_50_LIMIT") {
                        val rows = manage(p, ManagementOperation.LOGS_WATCHDOG)
                        rows.size == 50 && rows.all { it.endsWith("SSH_AUTHENTICATED") }
                    }
                    expect("${scope.wireName}_BACKUP_LOGS_50_LIMIT") {
                        val rows = manage(p, ManagementOperation.LOGS_BACKUP)
                        rows.size == 50 && rows.all { it.endsWith("BACKUP_OK") }
                    }
                    expect("${scope.wireName}_BACKUP_CREATED") {
                        manage(p, ManagementOperation.BACKUP_RUN) == listOf("BACKUP_OK")
                    }
                }
            }
            "restore" -> {
                for (scope in listOf(LinuxScope.TERMUX, LinuxScope.DEBIAN)) {
                    val rows = manage(profile(scope, ProfilePurpose.MANAGEMENT), ManagementOperation.RESTORE_STAGE)
                    expect("${scope.wireName}_RESTORE_STAGED") {
                        rows.size == 1 && rows.single().matches(
                            Regex("RESTORE_STAGED astra-[0-9]{20} astra-restore-[A-Za-z0-9_-]{1,32}")
                        )
                    }
                }
            }
            "denials" -> {
                for (scope in listOf(LinuxScope.TERMUX, LinuxScope.DEBIAN)) {
                    val other = if (scope == LinuxScope.TERMUX) LinuxScope.DEBIAN else LinuxScope.TERMUX
                    val admin = profile(scope, ProfilePurpose.MANAGEMENT)
                    val status = profile(scope, ProfilePurpose.STATUS)
                    expect("${scope.wireName}_STATUS_KEY_SERVER_DENIED") {
                        runCatching { direct(status, status.endpoint.user, scope) }.isFailure
                    }
                    expect("${scope.wireName}_CROSS_SCOPE_DENIED") {
                        runCatching { direct(admin, admin.endpoint.user, other) }.isFailure
                    }
                    val otherUser = if (scope == LinuxScope.TERMUX) "astra-debian" else "astra-termux"
                    expect("${scope.wireName}_CROSS_ACCOUNT_DENIED") {
                        runCatching { direct(admin, otherUser, scope) }.isFailure
                    }
                }
            }
            "timeout" -> {
                val p = profile(LinuxScope.TERMUX, ProfilePurpose.MANAGEMENT)
                val start = SystemClock.elapsedRealtime()
                val failed = runCatching { manage(p, ManagementOperation.SERVICES) }.isFailure
                val elapsed = SystemClock.elapsedRealtime() - start
                expect("SERVER_20S_DEADLINE_ENFORCED") { failed && elapsed in 18_000L..29_000L }
                receipts += "elapsed_ms=$elapsed"
            }
            "overflow" -> {
                val p = profile(LinuxScope.TERMUX, ProfilePurpose.MANAGEMENT)
                expect("CLIENT_16K_OUTPUT_LIMIT_ENFORCED") {
                    runCatching { manage(p, ManagementOperation.LOGS_BACKUP) }.isFailure
                }
            }
            "cleanup" -> {
                for (scope in listOf(LinuxScope.TERMUX, LinuxScope.DEBIAN)) {
                    LocalStatusConnections.delete(targetContext, scope, ProfilePurpose.MANAGEMENT)
                    LocalStatusConnections.delete(targetContext, scope, ProfilePurpose.STATUS)
                    expect("${scope.wireName}_BOTH_PROFILES_DELETED") {
                        LocalStatusConnections.load(targetContext, scope, ProfilePurpose.MANAGEMENT) == null &&
                            LocalStatusConnections.load(targetContext, scope, ProfilePurpose.STATUS) == null
                    }
                }
                expect("VAULT_EMPTY") { VaultStore(targetContext).root.toFile().list()?.isEmpty() == true }
            }
            else -> error("INVALID_PHASE")
        }
    }

    override fun onStart() {
        val result = Bundle()
        try {
            runPhase()
            result.putString("stream", "\nASTRA_MANAGEMENT_PASS api=${Build.VERSION.SDK_INT} phase=$phase checks=$checks\n" +
                receipts.joinToString("\n", postfix = "\n"))
            finish(Activity.RESULT_OK, result)
        } catch (error: Exception) {
            result.putString("stream", "\nASTRA_MANAGEMENT_FAIL api=${Build.VERSION.SDK_INT} phase=$phase step=$step class=${error.javaClass.simpleName}\n")
            finish(Activity.RESULT_CANCELED, result)
        } catch (error: LinkageError) {
            result.putString("stream", "\nASTRA_MANAGEMENT_FAIL api=${Build.VERSION.SDK_INT} phase=$phase step=$step class=${error.javaClass.simpleName}\n")
            finish(Activity.RESULT_CANCELED, result)
        }
    }
}
