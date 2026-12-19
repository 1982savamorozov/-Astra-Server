package com.atomgroup.astraserver.battery;

import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.BatteryManager;
import android.os.SystemClock;

/** Pull-only Android adapter; no receiver, background task or network permission. */
public final class AndroidBatteryReader {
    private static final int MISSING = Integer.MIN_VALUE;
    private AndroidBatteryReader() {}

    private static int extra(Intent intent, String key) {
        return intent == null ? MISSING : intent.getIntExtra(key, MISSING);
    }

    private static int property(Context context, BatteryManager manager, int key) {
        // Pre-28 target apps cannot distinguish unsupported properties from zero.
        if (manager == null || context.getApplicationInfo().targetSdkVersion < 28) return MISSING;
        try {
            return manager.getIntProperty(key);
        } catch (RuntimeException unavailable) {
            return MISSING;
        }
    }

    public static BatterySample read(Context context) {
        Intent sticky = context.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        BatteryManager manager = (BatteryManager) context.getSystemService(Context.BATTERY_SERVICE);
        Boolean present = sticky != null && sticky.hasExtra(BatteryManager.EXTRA_PRESENT)
                ? sticky.getBooleanExtra(BatteryManager.EXTRA_PRESENT, false) : null;
        return BatterySample.of(present,
                extra(sticky, BatteryManager.EXTRA_LEVEL), extra(sticky, BatteryManager.EXTRA_SCALE),
                extra(sticky, BatteryManager.EXTRA_TEMPERATURE), extra(sticky, BatteryManager.EXTRA_VOLTAGE),
                property(context, manager, BatteryManager.BATTERY_PROPERTY_CURRENT_NOW),
                property(context, manager, BatteryManager.BATTERY_PROPERTY_CURRENT_AVERAGE),
                extra(sticky, BatteryManager.EXTRA_STATUS), extra(sticky, BatteryManager.EXTRA_PLUGGED),
                System.currentTimeMillis(), SystemClock.elapsedRealtime());
    }
}
