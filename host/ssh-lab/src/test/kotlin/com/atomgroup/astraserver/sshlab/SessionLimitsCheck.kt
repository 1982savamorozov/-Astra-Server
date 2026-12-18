package com.atomgroup.astraserver.sshlab

import java.net.ServerSocket
import java.net.InetAddress
import java.net.SocketTimeoutException
import kotlin.concurrent.thread

fun main() {
    val capped = CappedOutput(3)
    capped.write(byteArrayOf(1, 2)); capped.write(3)
    check(capped.bytes().contentEquals(byteArrayOf(1, 2, 3)))
    check(runCatching { capped.write(4) }.isFailure)
    check(capped.overflow)
    check(runCatching { capped.bytes() }.isFailure)
    check(runCatching { capped.write(byteArrayOf()) }.isFailure)
    val bulk = CappedOutput(3)
    check(runCatching { bulk.write(byteArrayOf(1, 2, 3, 4), 0, 4) }.isFailure)
    check(bulk.overflow)
    check(runCatching { DeadlineSocket(0) }.isFailure)
    DeadlineSocket(1000).use { d ->
        check(runCatching { d.connect("192.0.2.1", 2022) }.exceptionOrNull() is IllegalArgumentException)
        check(!d.socket.isConnected)
        d.socket.close()
        check(!d.expired())
    }
    ServerSocket(0, 1, InetAddress.getLoopbackAddress()).use { server ->
        val worker = thread(isDaemon = true) {
            server.accept().use { peer -> peer.getInputStream().read() }
        }
        DeadlineSocket(300).use { d ->
            val socket = d.connect("127.0.0.1", server.localPort)
            socket.soTimeout = 0 // prove whole-budget alarm, not SO_TIMEOUT
            val start = System.nanoTime()
            check(runCatching { socket.getInputStream().read() }.isFailure)
            check((System.nanoTime() - start) / 1_000_000 < 2000)
            check(socket.isClosed)
            check(d.expired())
            check(runCatching { d.remainingMs() }.exceptionOrNull() is SocketTimeoutException)
        }
        worker.join(2000)
        check(!worker.isAlive)
    }
    println("SSH_LAB_LIMITS_PASS checks=17")
}
