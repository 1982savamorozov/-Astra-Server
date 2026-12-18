package com.atomgroup.astraserver.sshlab

import java.io.IOException
import java.io.OutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.net.SocketTimeoutException
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** Fixed-size sink; overflow is permanent, even if a transport swallows IOException. */
internal class CappedOutput(private val limit: Int) : OutputStream() {
    private val data = ByteArray(limit)
    private var count = 0
    @Volatile var overflow = false
        private set
    @Synchronized override fun write(b: Int) {
        reserve(1)
        data[count++] = b.toByte()
    }
    @Synchronized override fun write(b: ByteArray, off: Int, len: Int) {
        require(off >= 0 && len >= 0 && off <= b.size - len)
        reserve(len)
        b.copyInto(data, count, off, off + len)
        count += len
    }
    private fun reserve(len: Int) {
        if (overflow || len > limit - count) {
            overflow = true
            throw IOException("STATUS_OUTPUT_LIMIT")
        }
    }
    @Synchronized fun bytes(): ByteArray {
        check(!overflow) { "STATUS_OUTPUT_LIMIT" }
        return data.copyOf(count)
    }
}

/** Lab only: pre-created socket, loopback only, monotonic total I/O budget. */
internal class DeadlineSocket(private val budgetMs: Long) : AutoCloseable {
    init { require(budgetMs in 1..10_000) }
    private val start = System.nanoTime()
    val socket = Socket()
    private val timer = Executors.newSingleThreadScheduledExecutor { r ->
        Thread(r, "astra-ssh-lab-deadline").apply { isDaemon = true }
    }
    private val alarm = timer.schedule({ socket.close() }, budgetMs, TimeUnit.MILLISECONDS)
    fun expired(): Boolean = System.nanoTime() - start >= TimeUnit.MILLISECONDS.toNanos(budgetMs)
    fun remainingMs(): Int {
        val remaining = TimeUnit.MILLISECONDS.toNanos(budgetMs) - (System.nanoTime() - start)
        if (remaining <= 0 || socket.isClosed) throw SocketTimeoutException("STATUS_DEADLINE")
        return ((remaining + 999_999) / 1_000_000).toInt()
    }
    fun connect(host: String, port: Int): Socket {
        require(host == "127.0.0.1" && port in 1024..65535)
        socket.connect(InetSocketAddress(host, port), remainingMs())
        socket.soTimeout = remainingMs()
        return socket
    }
    override fun close() {
        try { socket.close() } finally { alarm.cancel(false); timer.shutdownNow() }
    }
}
