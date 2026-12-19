package com.atomgroup.astraserver

internal enum class LinuxScope(val wireName: String) {
    TERMUX("termux"), DEBIAN("debian")
}
internal enum class LinuxPhase { UNAVAILABLE, LOADING, RECEIVED, ERROR, STALE }
internal data class LinuxReading(val phase: LinuxPhase = LinuxPhase.UNAVAILABLE, val status: LinuxStatus? = null)

/** A reviewed transport must authenticate, bound and decode the response before returning. */
internal fun interface AuthenticatedLinuxStatusSource {
    suspend fun read(scope: LinuxScope): LinuxStatus
}

/** One instance per scope, owned by the UI thread; no I/O or persistence. */
internal class LinuxStatusState(private val scope: LinuxScope, private val maxAgeMillis: Long = 60_000L) {
    init { require(maxAgeMillis > 0) }
    private var generation = 0L
    private var phase = LinuxPhase.UNAVAILABLE
    private var sample: LinuxStatus? = null
    private var receivedAt = 0L

    fun begin(): Long {
        generation++
        phase = LinuxPhase.LOADING
        sample = null
        return generation
    }

    /** Caller must have authenticated the peer, bounded the response and checked success. */
    fun acceptAuthenticated(request: Long, decoded: LinuxStatus, nowMillis: Long) {
        if (request != generation || phase != LinuxPhase.LOADING) return
        if (nowMillis < 0 || decoded.scope != scope.wireName) { fail(request); return }
        sample = decoded
        receivedAt = nowMillis
        phase = LinuxPhase.RECEIVED
    }

    fun fail(request: Long) {
        if (request != generation || phase != LinuxPhase.LOADING) return
        sample = null
        phase = LinuxPhase.ERROR
    }

    fun disconnect() {
        generation++
        sample = null
        phase = LinuxPhase.UNAVAILABLE
    }

    /** Null means no current sample; zero means expired, including clock rollback. */
    fun remainingFreshMillis(nowMillis: Long): Long? {
        if (phase != LinuxPhase.RECEIVED) return null
        if (nowMillis < receivedAt) return 0L
        return (maxAgeMillis - (nowMillis - receivedAt)).coerceAtLeast(0L)
    }

    /** Monotonic elapsed time. Expired values are hidden, not presented as live. */
    fun reading(nowMillis: Long): LinuxReading {
        if (remainingFreshMillis(nowMillis) == 0L) {
            sample = null
            phase = LinuxPhase.STALE
        }
        return LinuxReading(phase, sample)
    }
}

internal fun LinuxStatus.memoryCapacity(): Capacity? =
    memoryTotalBytes?.let { total -> memoryAvailableBytes?.let { Capacity.of(total, it) } }

internal fun LinuxStatus.rootCapacity(): Capacity? =
    rootTotalBytes?.let { total -> rootAvailableBytes?.let { Capacity.of(total, it) } }
