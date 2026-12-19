package com.atomgroup.astraserver.batterytest;

import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.atomgroup.astraserver.battery.AndroidBatteryReader;
import com.atomgroup.astraserver.battery.BatterySample;
import java.util.Locale;

/** Temporary foreground-only diagnostic. No writes, logs, or network. */
public final class ProbeActivity extends Activity {
    private TextView output;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int pad = Math.round(16 * getResources().getDisplayMetrics().density);
        layout.setPadding(pad, pad, pad, pad);
        output = new TextView(this);
        output.setTextSize(17);
        output.setTextIsSelectable(true);
        Button refresh = new Button(this);
        refresh.setText("Refresh / Обновить");
        refresh.setOnClickListener(v -> sample());
        layout.addView(refresh);
        layout.addView(output);
        scroll.addView(layout);
        scroll.setOnApplyWindowInsetsListener((view, insets) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = insets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
            } else {
                view.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                    insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            }
            return insets;
        });
        setContentView(scroll);
        scroll.requestApplyInsets();
    }

    @Override protected void onResume() {
        super.onResume();
        sample();
    }

    private static String value(Object v) {
        return v == null ? "N/A" : v.toString();
    }

    private static String decimal(Double v) {
        return v == null ? "N/A" : String.format(Locale.ROOT, "%.2f", v);
    }

    private void sample() {
        try {
            BatterySample s = AndroidBatteryReader.read(this);
            output.setText("AS-002-BAT-03 / read-only test\n\n"
                + "present=" + value(s.present) + "\n"
                + "level_pct=" + decimal(s.levelPercent) + "\n"
                + "temperature_c=" + decimal(s.temperatureC) + "\n"
                + "voltage_mv=" + value(s.voltageMv) + "\n"
                + "current_ua=" + value(s.currentUa) + "\n"
                + "average_current_ua=" + value(s.averageCurrentUa) + "\n"
                + "status=" + value(s.status) + "\n"
                + "plugged=" + value(s.plugged) + "\n"
                + "sample_wall_ms=" + s.wallTimeMs + "\n"
                + "sample_elapsed_ms=" + s.elapsedTimeMs + "\n\n"
                + "Status: 2 charging, 3 discharging, 4 not charging, 5 full.\n"
                + "Plug flags: 0 none, 1 AC, 2 USB, 4 wireless, 8 dock.\n"
                + "Current sign is raw. N/A means unavailable.");
        } catch (RuntimeException unavailable) {
            output.setText("BATTERY_READ_FAILED: " + unavailable.getClass().getSimpleName());
        }
    }
}
