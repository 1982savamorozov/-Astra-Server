package com.atomgroup.astraserver

/** Resource values only; scope is a label, not a peer authentication result. */
data class LinuxStatus internal constructor(
    val scope: String,
    val uptimeSeconds: Long?,
    val memoryTotalBytes: Long?,
    val memoryAvailableBytes: Long?,
    val rootTotalBytes: Long?,
    val rootAvailableBytes: Long?,
)

object LinuxStatusDecoder {
    const val MAX_BYTES = 1024
    private val fields = setOf("version", "scope", "uptime_s", "memory_total_bytes",
        "memory_available_bytes", "root_total_bytes", "root_available_bytes")

    /** Input must already be bounded by the authenticated transport. No I/O here. */
    fun decode(raw: ByteArray, expectedScope: String): LinuxStatus {
        require(expectedScope == "termux" || expectedScope == "debian") { "INVALID_SCOPE" }
        require(raw.size <= MAX_BYTES && raw.all { it.toInt() in 0..127 }) { "INVALID_STATUS_BYTES" }
        val values = FlatJson(raw.toString(Charsets.US_ASCII)).read()
        require(values.keys == fields && values["version"] == 1L && values["scope"] == expectedScope) {
            "INVALID_STATUS_SCHEMA"
        }
        fun metric(key: String): Long? {
            val value = values[key]
            require(value == null || value is Long && value >= 0) { "INVALID_STATUS_METRIC" }
            return value as Long?
        }
        val uptime = metric("uptime_s")
        val memoryTotal = metric("memory_total_bytes")
        val memoryAvailable = metric("memory_available_bytes")
        val rootTotal = metric("root_total_bytes")
        val rootAvailable = metric("root_available_bytes")
        fun capacity(total: Long?, available: Long?) {
            require((total == null && available == null) ||
                (total != null && available != null && total > 0 && available <= total)) { "INVALID_STATUS_CAPACITY" }
        }
        capacity(memoryTotal, memoryAvailable)
        capacity(rootTotal, rootAvailable)
        return LinuxStatus(expectedScope, uptime, memoryTotal, memoryAvailable, rootTotal, rootAvailable)
    }

    // Deliberately only the flat object and scalar types used by protocol v1.
    // No nested collections, recursion, numeric coercion or duplicate keys.
    private class FlatJson(private val text: String) {
        private var pos = 0
        private fun invalid(): Nothing = throw IllegalArgumentException("INVALID_STATUS_JSON")
        private fun peek(): Char? = text.getOrNull(pos)
        private fun ws() { while (peek() in listOf(' ', '\t', '\r', '\n')) pos++ }
        private fun take(c: Char): Boolean = if (peek() == c) { pos++; true } else false
        private fun need(c: Char) { if (!take(c)) invalid() }

        fun read(): Map<String, Any?> {
            val result = mutableMapOf<String, Any?>()
            ws(); need('{'); ws()
            if (!take('}')) {
                while (true) {
                    ws(); val key = string()
                    if (result.containsKey(key)) invalid()
                    ws(); need(':'); ws()
                    result[key] = value()
                    ws(); if (take('}')) break
                    need(',')
                }
            }
            ws(); if (pos != text.length) invalid()
            return result
        }

        private fun value(): Any? = when (peek()) {
            '"' -> string()
            'n' -> { if (!text.startsWith("null", pos)) invalid(); pos += 4; null }
            '-', in '0'..'9' -> number()
            else -> invalid()
        }

        private fun number(): Long {
            val start = pos
            take('-')
            if (!take('0')) {
                if (peek() !in '1'..'9') invalid()
                while (peek() in '0'..'9') pos++
            }
            return text.substring(start, pos).toLongOrNull() ?: invalid()
        }

        private fun string(): String {
            need('"')
            val out = StringBuilder()
            while (true) {
                val c = peek() ?: invalid()
                pos++
                when (c) {
                    '"' -> return out.toString()
                    '\\' -> {
                        val escape = peek() ?: invalid(); pos++
                        out.append(when (escape) {
                            '"', '\\', '/' -> escape
                            'b' -> '\b'
                            'f' -> '\u000c'
                            'n' -> '\n'
                            'r' -> '\r'
                            't' -> '\t'
                            'u' -> {
                                if (pos + 4 > text.length) invalid()
                                val hex = text.substring(pos, pos + 4)
                                if (hex.any { it !in '0'..'9' && it !in 'a'..'f' && it !in 'A'..'F' }) invalid()
                                pos += 4
                                hex.toInt(16).toChar()
                            }
                            else -> invalid()
                        })
                    }
                    else -> { if (c.code < 32) invalid(); out.append(c) }
                }
            }
        }
    }
}
