package com.atomgroup.astraserver

/** Values are Android-host observations, never guest or workload health. */
data class Capacity private constructor(val totalBytes: Long, val availableBytes: Long) {
    val usedBytes: Long get() = totalBytes - availableBytes
    companion object {
        fun of(totalBytes: Long, availableBytes: Long): Capacity? =
            if (totalBytes > 0 && availableBytes in 0..totalBytes)
                Capacity(totalBytes, availableBytes) else null
    }
}

fun uptimeSeconds(elapsedMillis: Long): Long? =
    if (elapsedMillis >= 0) elapsedMillis / 1000 else null

/** CPU count visible to this runtime, not CPU utilization or physical core count. */
internal fun availableProcessorCount(count: Int): Int? = count.takeIf { it > 0 }

/** Android cumulative traffic counters; negative values denote unsupported/invalid data. */
internal fun trafficCounter(bytes: Long): Long? = bytes.takeIf { it >= 0 }

enum class HostThermalLevel { NONE, LIGHT, MODERATE, SEVERE, CRITICAL, EMERGENCY, SHUTDOWN }

/** Android PowerManager thermal severity values, not temperatures in degrees. */
internal fun hostThermalLevel(status: Int): HostThermalLevel? =
    when (status) {
        0 -> HostThermalLevel.NONE
        1 -> HostThermalLevel.LIGHT
        2 -> HostThermalLevel.MODERATE
        3 -> HostThermalLevel.SEVERE
        4 -> HostThermalLevel.CRITICAL
        5 -> HostThermalLevel.EMERGENCY
        6 -> HostThermalLevel.SHUTDOWN
        else -> null
    }
