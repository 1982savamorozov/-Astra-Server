package com.atomgroup.astraserver.connection

import com.atomgroup.astraserver.LinuxScope
import com.atomgroup.astraserver.LocalStatusEndpoint
import java.util.Base64
import java.util.UUID
import org.junit.Assert.*
import org.junit.Test

class ManagementProtocolTest {
    private fun record(seed: Byte) = "ssh-ed25519 " + Base64.getEncoder().encodeToString(
        byteArrayOf(0,0,0,11) + "ssh-ed25519".toByteArray(Charsets.US_ASCII) +
            byteArrayOf(0,0,0,32) + ByteArray(32) { seed })

    @Test fun purposeBoundMetadataAndVault() {
        val endpoint = requireNotNull(LocalStatusEndpoint.parse(LinuxScope.DEBIAN, "8022", "astra", record(1)))
        val status = StatusProfile(UUID.randomUUID(), endpoint, record(2), true)
        val admin = StatusProfile(status.id, endpoint, status.publicKey, true, ProfilePurpose.MANAGEMENT)
        assertFalse(status.binding().aad().contentEquals(admin.binding().aad()))
        assertNull(StatusProfile.decode(LinuxScope.DEBIAN, admin.encode()))
        assertNull(StatusProfile.decode(LinuxScope.DEBIAN, status.encode(), ProfilePurpose.MANAGEMENT))
        assertEquals(admin.encode(), StatusProfile.decode(LinuxScope.DEBIAN, admin.encode(), ProfilePurpose.MANAGEMENT)?.encode())
    }

    private fun decode(op: ManagementOperation, body: String, scope: LinuxScope = LinuxScope.DEBIAN) =
        ManagementReceipt.decode(scope, op, (op.command(scope) + "\n" + body + "\n").toByteArray())

    @Test fun acceptsOnlyTypedReceipts() {
        assertEquals(listOf("watchdog RUNNING", "backup STOPPED"), decode(ManagementOperation.SERVICES, "watchdog RUNNING\nbackup STOPPED").lines)
        assertEquals(listOf("NOT_DUE"), decode(ManagementOperation.BACKUP_RUN, "NOT_DUE").lines)
        assertEquals(listOf("100 BACKUP_OK"), decode(ManagementOperation.LOGS_BACKUP, "100 BACKUP_OK").lines)
        assertEquals(listOf("REQUEST_FAILED UNKNOWN"), decode(ManagementOperation.STOP_BACKUP, "REQUEST_FAILED UNKNOWN").lines)
    }

    @Test fun wrongScopeOperationAndRawOutputRejected() {
        val raw = (ManagementOperation.SERVICES.command(LinuxScope.TERMUX) + "\nwatchdog RUNNING\nbackup UNKNOWN\n").toByteArray()
        assertTrue(runCatching { ManagementReceipt.decode(LinuxScope.DEBIAN, ManagementOperation.SERVICES, raw) }.isFailure)
        for (body in listOf("watchdog RUNNING\nbackup UNKNOWN\nsecret", "watchdog UP\nbackup UNKNOWN", "\u001b[0m", "x".repeat(16384))) {
            assertTrue(runCatching { decode(ManagementOperation.SERVICES, body) }.isFailure)
        }
        assertTrue(runCatching { decode(ManagementOperation.LOGS_BACKUP, "100 SSH_AUTHENTICATED") }.isFailure)
    }

    @Test fun stageReceiptCannotReferToLivePath() {
        assertEquals(1, decode(ManagementOperation.RESTORE_STAGE, "RESTORE_STAGED astra-00000000000000000001 astra-restore-abcd").lines.size)
        assertTrue(runCatching { decode(ManagementOperation.RESTORE_STAGE, "RESTORE_STAGED astra-00000000000000000001 /etc") }.isFailure)
        assertTrue(ManagementOperation.RESTORE_STAGE.mutation)
        assertFalse(ManagementOperation.SERVICES.mutation)
    }
}
