package com.atomgroup.astraserver

import android.app.ActivityManager
import android.content.Context
import android.net.TrafficStats
import android.os.Build
import android.os.PowerManager
import android.os.StatFs
import android.os.SystemClock
import com.atomgroup.astraserver.battery.AndroidBatteryReader
import com.atomgroup.astraserver.battery.BatterySample

data class HostSnapshot(
    val memory: Capacity?,
    val storage: Capacity?,
    val uptime: Long?,
    val battery: BatterySample?,
    val availableProcessors: Int? = null,
    val receivedBytes: Long? = null,
    val transmittedBytes: Long? = null,
    val thermal: HostThermalLevel? = null,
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
            availableProcessors = readOrNull { availableProcessorCount(Runtime.getRuntime().availableProcessors()) },
            receivedBytes = readOrNull { trafficCounter(TrafficStats.getTotalRxBytes()) },
            transmittedBytes = readOrNull { trafficCounter(TrafficStats.getTotalTxBytes()) },
            thermal = readOrNull {
                if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) null
                else context.getSystemService(PowerManager::class.java)?.currentThermalStatus?.let(::hostThermalLevel)
            },
        )
    }
}
