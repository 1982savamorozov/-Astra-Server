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
