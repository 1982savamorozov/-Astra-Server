package com.atomgroup.astraserver.battery;

public final class BatterySampleTest {
    private static int checks;
    private static void eq(Object expected, Object actual) {
        if (!java.util.Objects.equals(expected, actual)) {
            throw new AssertionError("Expected " + expected + ", got " + actual);
        }
        checks++;
    }
    public static void main(String[] args) {
        int missing = Integer.MIN_VALUE;
        BatterySample s = BatterySample.of(true, 90, 100, 318, 4254, -123456, 0, 3, 0, 1000, 2000);
        eq(90.0, s.levelPercent); eq(31.8, s.temperatureC); eq(4254, s.voltageMv);
        eq(-123456, s.currentUa); eq(0, s.averageCurrentUa); eq(3, s.status); eq(0, s.plugged);
        eq(1000L, s.wallTimeMs); eq(2000L, s.elapsedTimeMs);
        s = BatterySample.of(true, 1, 3, -50, 4000, 100, missing, 2, 2, 1, 2);
        eq(100.0 / 3, s.levelPercent); eq(-5.0, s.temperatureC); eq(100, s.currentUa);
        eq(null, s.averageCurrentUa); eq(2, s.status); eq(2, s.plugged);
        s = BatterySample.of(true, 0, 100, 0, 0, 0, missing, 1, -1, 0, 0);
        eq(0.0, s.levelPercent); eq(0.0, s.temperatureC); eq(null, s.voltageMv); eq(0, s.currentUa);
        eq(null, s.status); eq(null, s.plugged);
        s = BatterySample.of(true, 101, 100, missing, missing, missing, missing, 99, 16, 0, 0);
        eq(null, s.levelPercent); eq(null, s.temperatureC); eq(null, s.voltageMv); eq(null, s.currentUa);
        eq(null, s.status); eq(null, s.plugged);
        s = BatterySample.of(false, 50, 100, 300, 4000, 100, 200, 2, 1, 0, 0);
        eq(false, s.present); eq(null, s.levelPercent); eq(null, s.currentUa); eq(null, s.status); eq(1, s.plugged);
        s = BatterySample.of(null, 50, 100, 300, 4000, 100, 200, 2, 3, 0, 0);
        eq(null, s.present); eq(null, s.temperatureC); eq(null, s.averageCurrentUa); eq(3, s.plugged);
        eq(null, BatterySample.of(true, 1, 0, 2000, -1, missing, missing, 4, 8, 0, 0).levelPercent);
        System.out.println("BATTERY_SAMPLE_PASS checks=" + checks);
    }
}
