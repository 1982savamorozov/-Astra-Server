package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxScope

internal enum class ManagementOperation(val wire: String, val mutation: Boolean, val budgetMillis: Long = 30_000L) {
    SERVICES("services", false),
    START_WATCHDOG("start-watchdog", true), STOP_WATCHDOG("stop-watchdog", true), RESTART_WATCHDOG("restart-watchdog", true),
    START_BACKUP("start-backup", true), STOP_BACKUP("stop-backup", true), RESTART_BACKUP("restart-backup", true),
    LOGS_WATCHDOG("logs-watchdog", false), LOGS_BACKUP("logs-backup", false),
    BACKUP_RUN("backup-run", true, 205_000L), RESTORE_STAGE("restore-stage", true, 205_000L);

    fun command(scope: LinuxScope) = "astra-manage-v1 " + scope.wireName + " " + wire
}

internal data class ManagementReceipt(val lines: List<String>) {
    companion object {
        const val MAX_BYTES = 16_384
        private val states = setOf("RUNNING", "STOPPED", "UNKNOWN")
        private val backupCodes = setOf("BACKUP_OK", "BACKUP_ROTATION_DEFERRED", "NOT_DUE", "BUSY", "BACKUP_FAILED")
        private val watchdogCodes = setOf("SSH_AUTHENTICATED", "DISCOVERY_FAILED", "SSH_UNREACHABLE", "SSH_AUTH_FAILED", "WATCHDOG_FAILED")
        private val sharedCodes = setOf("OPERATION_TIMEOUT", "BACKUP_FAILED", "WATCHDOG_FAILED")
        private val restore = Regex("RESTORE_STAGED astra-[0-9]{20} astra-restore-[A-Za-z0-9_-]{1,32}")

        fun decode(scope: LinuxScope, operation: ManagementOperation, bytes: ByteArray): ManagementReceipt {
            require(bytes.isNotEmpty() && bytes.size <= MAX_BYTES &&
                bytes.all { it.toInt() == 10 || it.toInt() in 32..126 }) { "INVALID_MANAGEMENT_REPLY" }
            val text = bytes.toString(Charsets.US_ASCII)
            require(text.endsWith("\n"))
            val rows = text.dropLast(1).split('\n')
            require(rows.firstOrNull() == operation.command(scope))
            val lines = rows.drop(1)
            val valid = when (operation) {
                ManagementOperation.SERVICES -> lines.size == 2 &&
                    lines[0] in states.map { "watchdog $it" } && lines[1] in states.map { "backup $it" }
                ManagementOperation.LOGS_BACKUP, ManagementOperation.LOGS_WATCHDOG -> {
                    val codes = (if (operation == ManagementOperation.LOGS_BACKUP) backupCodes else watchdogCodes) + sharedCodes
                    lines == listOf("NO_RECEIPTS") || lines.size in 1..50 && lines.all {
                        val parts = it.split(' ')
                        parts.size == 2 && parts[0].matches(Regex("[0-9]{1,10}")) && parts[1] in codes
                    }
                }
                ManagementOperation.BACKUP_RUN -> lines.size == 1 && lines[0] in backupCodes
                ManagementOperation.RESTORE_STAGE -> lines.size == 1 && restore.matches(lines[0])
                else -> lines.size == 1 && lines[0] in states.flatMap { listOf("REQUEST_COMPLETED $it", "REQUEST_FAILED $it") }
            }
            require(valid) { "INVALID_MANAGEMENT_RECEIPT" }
            return ManagementReceipt(lines)
        }
    }
}
