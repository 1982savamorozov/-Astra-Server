package com.atomgroup.astraserver

import org.junit.Assert.*
import org.junit.Test

class HostTelemetryTest {
    @Test fun processorCountMustBePositive() {
        assertNull(availableProcessorCount(-1))
        assertNull(availableProcessorCount(0))
        assertEquals(1, availableProcessorCount(1))
        assertEquals(8, availableProcessorCount(8))
    }

    @Test fun unsupportedTrafficIsNotZero() {
        assertNull(trafficCounter(-1))
        assertNull(trafficCounter(Long.MIN_VALUE))
        assertEquals(0L, trafficCounter(0))
    }

    @Test fun cumulativeTrafficKeepsFullLongRange() {
        assertEquals(4294967296L, trafficCounter(4294967296L))
        assertEquals(Long.MAX_VALUE, trafficCounter(Long.MAX_VALUE))
    }

    @Test fun thermalSeverityMappingAndUnknownValues() {
        val expected = listOf(HostThermalLevel.NONE, HostThermalLevel.LIGHT,
            HostThermalLevel.MODERATE, HostThermalLevel.SEVERE, HostThermalLevel.CRITICAL,
            HostThermalLevel.EMERGENCY, HostThermalLevel.SHUTDOWN)
        expected.forEachIndexed { index, level -> assertEquals(level, hostThermalLevel(index)) }
        assertNull(hostThermalLevel(-1))
        assertNull(hostThermalLevel(7))
    }
}
