package com.atomgroup.astraserver.battery;

/** Read-only snapshot. Null denotes an unavailable or invalid field. */
public final class BatterySample {
    public final Boolean present;
    public final Double levelPercent, temperatureC;
    public final Integer voltageMv, currentUa, averageCurrentUa, status, plugged;
    public final long wallTimeMs, elapsedTimeMs;

    private BatterySample(Boolean present, int level, int scale, int temperature,
            int voltage, int current, int average, int status, int plugged,
            long wallTimeMs, long elapsedTimeMs) {
        this.present = present;
        boolean valid = Boolean.TRUE.equals(present);
        this.levelPercent = valid && scale > 0 && level >= 0 && level <= scale
                ? 100.0 * level / scale : null;
        this.temperatureC = valid && temperature >= -1000 && temperature <= 1500
                ? temperature / 10.0 : null;
        this.voltageMv = valid && voltage > 0 ? voltage : null;
        this.currentUa = valid && current != Integer.MIN_VALUE ? current : null;
        this.averageCurrentUa = valid && average != Integer.MIN_VALUE ? average : null;
        this.status = valid && status >= 2 && status <= 5 ? status : null;
        this.plugged = plugged >= 0 && plugged <= 15 ? plugged : null;
        this.wallTimeMs = wallTimeMs;
        this.elapsedTimeMs = elapsedTimeMs;
    }

    public static BatterySample of(Boolean present, int level, int scale, int temperature,
            int voltage, int current, int average, int status, int plugged,
            long wallTimeMs, long elapsedTimeMs) {
        return new BatterySample(present, level, scale, temperature, voltage, current,
                average, status, plugged, wallTimeMs, elapsedTimeMs);
    }
}
