package com.atomgroup.astraserver

import org.junit.Assert.*
import org.junit.Test

class LinuxStatusStateTest {
    private fun sample(scope: String = "termux", memory: String = "100", available: String = "40") =
        LinuxStatusDecoder.decode(
            """{"version":1,"scope":"$scope","uptime_s":120,"memory_total_bytes":$memory,"memory_available_bytes":$available,"root_total_bytes":200,"root_available_bytes":0}""".toByteArray(),
            scope,
        )

    @Test fun noDataWithoutTransport() {
        assertEquals(LinuxReading(), LinuxStatusState(LinuxScope.TERMUX).reading(0))
    }

    @Test fun validResponseAndCapacity() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        val token = state.begin()
        assertEquals(LinuxReading(LinuxPhase.LOADING), state.reading(10))
        state.acceptAuthenticated(token, sample(), 10)
        val reading = state.reading(11)
        assertEquals(LinuxPhase.RECEIVED, reading.phase)
        val status = requireNotNull(reading.status)
        assertEquals(60L, status.memoryCapacity()!!.usedBytes)
        assertEquals(200L, status.rootCapacity()!!.usedBytes)
        assertEquals(120L, status.uptimeSeconds!!)
    }

    @Test fun absentMetricsStayUnknown() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        state.acceptAuthenticated(state.begin(), sample(memory = "null", available = "null"), 0)
        assertNull(state.reading(0).status!!.memoryCapacity())
    }

    @Test fun scopeMismatchFailsWithoutLeakingData() {
        val state = LinuxStatusState(LinuxScope.DEBIAN)
        state.acceptAuthenticated(state.begin(), sample(), 0)
        assertEquals(LinuxReading(LinuxPhase.ERROR), state.reading(0))
    }

    @Test fun independentScopesAndRefresh() {
        val termux = LinuxStatusState(LinuxScope.TERMUX)
        val debian = LinuxStatusState(LinuxScope.DEBIAN)
        termux.acceptAuthenticated(termux.begin(), sample(), 0)
        debian.acceptAuthenticated(debian.begin(), sample("debian"), 0)
        termux.begin()
        assertEquals(LinuxReading(LinuxPhase.LOADING), termux.reading(1))
        assertEquals("debian", debian.reading(1).status!!.scope)
    }

    @Test fun expiredDataHiddenAtBoundary() {
        val state = LinuxStatusState(LinuxScope.TERMUX, 100)
        state.acceptAuthenticated(state.begin(), sample(), 20)
        assertEquals(LinuxPhase.RECEIVED, state.reading(119).phase)
        assertEquals(LinuxReading(LinuxPhase.STALE), state.reading(120))
        assertEquals(LinuxReading(LinuxPhase.STALE), state.reading(21))
    }

    @Test fun clockRollbackInvalidatesSample() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        state.acceptAuthenticated(state.begin(), sample(), 20)
        assertEquals(LinuxReading(LinuxPhase.STALE), state.reading(19))
    }

    @Test fun oldResponsesAndDuplicateCompletionIgnored() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        val previous = state.begin()
        val current = state.begin()
        state.acceptAuthenticated(previous, sample(), 0)
        state.fail(previous)
        assertEquals(LinuxPhase.LOADING, state.reading(0).phase)
        state.acceptAuthenticated(current, sample(), 0)
        state.fail(current)
        assertEquals(LinuxPhase.RECEIVED, state.reading(1).phase)
    }

    @Test fun failureAndDisconnectClearData() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        state.acceptAuthenticated(state.begin(), sample(), 0)
        val token = state.begin()
        state.fail(token)
        assertEquals(LinuxReading(LinuxPhase.ERROR), state.reading(1))
        val pending = state.begin()
        state.disconnect()
        state.acceptAuthenticated(pending, sample(), 2)
        assertEquals(LinuxReading(), state.reading(2))
    }

    @Test fun negativeClockFails() {
        val state = LinuxStatusState(LinuxScope.TERMUX)
        state.acceptAuthenticated(state.begin(), sample(), -1)
        assertEquals(LinuxReading(LinuxPhase.ERROR), state.reading(0))
    }

    @Test fun elapsedBudgetRecomputedOnResume() {
        val state = LinuxStatusState(LinuxScope.TERMUX, 100)
        assertNull(state.remainingFreshMillis(0))
        state.acceptAuthenticated(state.begin(), sample(), 20)
        assertEquals(70L, state.remainingFreshMillis(50)!!)
        assertEquals(0L, state.remainingFreshMillis(130)!!)
        assertEquals(LinuxReading(LinuxPhase.STALE), state.reading(130))
        assertNull(state.remainingFreshMillis(131))
    }

    @Test fun refreshResetsExpiryEvenForIdenticalData() {
        val state = LinuxStatusState(LinuxScope.TERMUX, 100)
        state.acceptAuthenticated(state.begin(), sample(), 20)
        state.acceptAuthenticated(state.begin(), sample(), 90)
        assertEquals(70L, state.remainingFreshMillis(120)!!)
        assertEquals(LinuxPhase.RECEIVED, state.reading(120).phase)
        assertEquals(LinuxPhase.STALE, state.reading(190).phase)
    }
}
