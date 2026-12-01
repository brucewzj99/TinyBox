package com.tinybox.bridge;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothManager;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.widget.*;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Locale;

public class MainActivity extends Activity {
    static final int SCAN = 1, START = 2;
    EditText mac,key;
    Button scan;
    String selectedAddress, selectedName;
    SharedPreferences prefs;
    final DisplayScanner scanner = new DisplayScanner();
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        prefs=getSharedPreferences("bridge",MODE_PRIVATE);
        LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(32,48,32,32);
        TextView title=new TextView(this);title.setText("TinyBox");title.setTextSize(28);layout.addView(title);
        TextView desc=new TextView(this);desc.setText("Start the local Python backend, scan for the ID shown on your TinyScreen, and enter the bridge key. Connection status is shown in the foreground notification.");layout.addView(desc);
        selectedAddress = prefs.getString("mac", "");
        selectedName = prefs.getString("name", "");
        scan = new Button(this);
        scan.setText("Scan for TinyBox");
        scan.setOnClickListener(v -> {
            if (requestAccess(SCAN)) discover();
        });
        layout.addView(scan);
        mac=new EditText(this);mac.setSingleLine(true);mac.setHint("Bluetooth address");mac.setText(selectedAddress);layout.addView(mac);
        key=new EditText(this);key.setSingleLine(true);key.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);key.setHint("Local bridge key");key.setText(prefs.getString("key",""));layout.addView(key);
        Button start=new Button(this);start.setText("Save and start");start.setOnClickListener(v->start());layout.addView(start);
        Button stop=new Button(this);stop.setText("Stop bridge");stop.setOnClickListener(v->stopService(new Intent(this,BridgeService.class)));layout.addView(stop);
        ScrollView scroll=new ScrollView(this);scroll.addView(layout);setContentView(scroll);
    }
    void discover() {
        BluetoothAdapter adapter = getSystemService(BluetoothManager.class).getAdapter();
        if (adapter == null || !adapter.isEnabled()) {
            Toast.makeText(this, "Turn on Bluetooth", Toast.LENGTH_LONG).show();
            return;
        }
        scan.setEnabled(false);
        scan.setText("Scanning…");
        LinkedHashMap<String, String> displays = new LinkedHashMap<>();
        scanner.start(adapter, Collections.emptyList(), ScanSettings.SCAN_MODE_LOW_LATENCY, new DisplayScanner.Listener() {
            @Override public void found(ScanResult result) {
                String name = DisplayScanner.name(result);
                if (DisplayScanner.hasBoardId(name) || "BlueNRG".equalsIgnoreCase(name)) {
                    displays.put(result.getDevice().getAddress(), name);
                }
            }

            @Override public void finished(String error) {
                scan.setEnabled(true);
                scan.setText("Scan for TinyBox");
                if (displays.isEmpty()) {
                    String message = error == null ? "No display found. Power on TinyBox and disconnect other bridges." : error;
                    Toast.makeText(MainActivity.this, message, Toast.LENGTH_LONG).show();
                    return;
                }
                String[] addresses = displays.keySet().toArray(new String[0]);
                String[] labels = new String[addresses.length];
                for (int i = 0; i < addresses.length; i++) {
                    labels[i] = displays.get(addresses[i]) + "  •  " + addresses[i];
                }
                new AlertDialog.Builder(MainActivity.this).setTitle("Choose your display")
                    .setItems(labels, (dialog, index) -> {
                        selectedAddress = addresses[index];
                        selectedName = displays.get(selectedAddress);
                        mac.setText(selectedAddress);
                    }).show();
            }
        });
    }

    void start(){
        String address=mac.getText().toString().trim().toUpperCase(Locale.ROOT),token=key.getText().toString().trim();
        if(!BluetoothAdapter.checkBluetoothAddress(address)||!token.matches("[a-f0-9]{48}")){
            Toast.makeText(this,"Check address and 48-character bridge key",Toast.LENGTH_LONG).show();return;
        }
        String name = address.equals(selectedAddress) && DisplayScanner.hasBoardId(selectedName) ? selectedName : "";
        prefs.edit().putString("mac",address).putString("name",name).putString("key",token).apply();
        if (requestAccess(START)) launch();
    }

    boolean requestAccess(int action) {
        ArrayList<String> missing=new ArrayList<>();
        if(Build.VERSION.SDK_INT>=31&&checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.BLUETOOTH_CONNECT);
        if(Build.VERSION.SDK_INT>=31&&checkSelfPermission(Manifest.permission.BLUETOOTH_SCAN)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.BLUETOOTH_SCAN);
        if(Build.VERSION.SDK_INT<31&&checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.ACCESS_FINE_LOCATION);
        if(action==START&&Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.POST_NOTIFICATIONS);
        if(missing.isEmpty()) return true;
        requestPermissions(missing.toArray(new String[0]),action);
        return false;
    }
    void launch(){stopService(new Intent(this,BridgeService.class));startForegroundService(new Intent(this,BridgeService.class));}
    @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] results){
        super.onRequestPermissionsResult(request,permissions,results);
        if (request != SCAN && request != START) return;
        boolean granted = Build.VERSION.SDK_INT >= 31
            ? checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED
                && checkSelfPermission(Manifest.permission.BLUETOOTH_SCAN) == PackageManager.PERMISSION_GRANTED
            : checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        if (!granted) {
            Toast.makeText(this, "Allow Bluetooth discovery permissions in Settings", Toast.LENGTH_LONG).show();
        } else if (request == SCAN) {
            discover();
        } else {
            launch();
        }
    }

    @Override protected void onStop() {
        scanner.stop();
        scan.setEnabled(true);
        scan.setText("Scan for TinyBox");
        super.onStop();
    }
}
