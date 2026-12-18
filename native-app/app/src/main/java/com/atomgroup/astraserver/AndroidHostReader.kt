package com.atomgroup.astraserver

import android.app.ActivityManager
import android.content.Context
import android.os.StatFs
import android.os.SystemClock
import com.atomgroup.astraserver.battery.AndroidBatteryReader
import com.atomgroup.astraserver.battery.BatterySample

data class HostSnapshot(
    val memory: Capacity?,
    val storage: Capacity?,
    val uptime: Long?,
    val battery: BatterySample?,
)

object AndroidHostReader {
    private inline fun <T> readOrNull(read: () -> T?): T? =
        try { read() } catch (_: RuntimeException) { null }

    /** Must be called off the main thread. Each unavailable field is independent. */
    fun read(context: Context): HostSnapshot {
        val memory = readOrNull {
            val manager = context.getSystemService(ActivityManager::class.java)
                ?: return@readOrNull null
            val info = ActivityManager.MemoryInfo()
            manager.getMemoryInfo(info)
            Capacity.of(info.totalMem, info.availMem)
        }
        val storage = readOrNull {
            val stat = StatFs(context.filesDir.absolutePath)
            Capacity.of(stat.totalBytes, stat.availableBytes)
        }
        return HostSnapshot(
            memory, storage, uptimeSeconds(SystemClock.elapsedRealtime()),
            readOrNull { AndroidBatteryReader.read(context) },
        )
    }
}
