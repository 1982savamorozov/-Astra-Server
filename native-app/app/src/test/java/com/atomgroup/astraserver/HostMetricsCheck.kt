package com.atomgroup.astraserver

fun main() {
    check(Capacity.of(100, 25)?.usedBytes == 75L)
    check(Capacity.of(100, 0)?.usedBytes == 100L)
    check(Capacity.of(100, 100)?.usedBytes == 0L)
    check(Capacity.of(0, 0) == null)
    check(Capacity.of(-1, 0) == null)
    check(Capacity.of(100, -1) == null)
    check(Capacity.of(100, 101) == null)
    check(Capacity.of(Long.MAX_VALUE, 0)?.usedBytes == Long.MAX_VALUE)
    check(uptimeSeconds(0) == 0L)
    check(uptimeSeconds(1999) == 1L)
    check(uptimeSeconds(-1) == null)
    println("HOST_METRICS_PASS checks=11")
}
