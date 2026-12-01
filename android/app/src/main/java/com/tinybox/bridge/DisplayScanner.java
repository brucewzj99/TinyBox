package com.tinybox.bridge;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanRecord;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.os.Handler;
import android.os.Looper;
import java.util.List;

final class DisplayScanner {
    interface Listener {
        void found(ScanResult result);
        void finished(String error);
    }

    private final Handler handler = new Handler(Looper.getMainLooper());
    private BluetoothLeScanner scanner;
    private ScanCallback callback;
    private Runnable timeout;

    static String name(ScanResult result) {
        ScanRecord record = result.getScanRecord();
        return record == null ? null : record.getDeviceName();
    }

    static boolean hasBoardId(String name) {
        return name != null && name.matches("TinyBox-[0-9A-F]{8}");
    }

    void start(BluetoothAdapter adapter, List<ScanFilter> filters, int mode, Listener listener) {
        stop();
        try {
            scanner = adapter.getBluetoothLeScanner();
            if (scanner == null) {
                listener.finished("Turn on Bluetooth");
                return;
            }
            callback = new ScanCallback() {
                @Override public void onScanResult(int type, ScanResult result) {
                    handler.post(() -> {
                        if (callback == this) listener.found(result);
                    });
                }

                @Override public void onScanFailed(int code) {
                    handler.post(() -> {
                        if (callback != this) return;
                        stop();
                        listener.finished("Bluetooth scan failed (" + code + ")");
                    });
                }
            };
            timeout = () -> {
                stop();
                listener.finished(null);
            };
            scanner.startScan(filters, new ScanSettings.Builder().setScanMode(mode).build(), callback);
            handler.postDelayed(timeout, 8000);
        } catch (SecurityException | IllegalStateException e) {
            stop();
            listener.finished("Bluetooth scan unavailable. Check permissions and Bluetooth.");
        }
    }

    void stop() {
        if (timeout != null) handler.removeCallbacks(timeout);
        if (scanner != null && callback != null) {
            try {
                scanner.stopScan(callback);
            } catch (SecurityException | IllegalStateException ignored) {}
        }
        scanner = null;
        callback = null;
        timeout = null;
    }
}
