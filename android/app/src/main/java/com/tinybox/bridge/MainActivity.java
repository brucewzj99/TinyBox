package com.tinybox.bridge;

import android.Manifest;
import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.widget.*;
import java.util.ArrayList;
import java.util.Locale;

public class MainActivity extends Activity {
    EditText mac,key;
    SharedPreferences prefs;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        prefs=getSharedPreferences("bridge",MODE_PRIVATE);
        LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(32,48,32,32);
        TextView title=new TextView(this);title.setText("TinyBox");title.setTextSize(28);layout.addView(title);
        TextView desc=new TextView(this);desc.setText("Turn on Bluetooth and start the local Python backend. Enter the BlueNRG address and local bridge key. Connection status is shown in the foreground notification.");layout.addView(desc);
        mac=new EditText(this);mac.setSingleLine(true);mac.setHint("AA:BB:CC:DD:EE:FF");mac.setText(prefs.getString("mac",""));layout.addView(mac);
        key=new EditText(this);key.setSingleLine(true);key.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);key.setHint("Local bridge key");key.setText(prefs.getString("key",""));layout.addView(key);
        Button start=new Button(this);start.setText("Save and start");start.setOnClickListener(v->start());layout.addView(start);
        Button stop=new Button(this);stop.setText("Stop bridge");stop.setOnClickListener(v->stopService(new Intent(this,BridgeService.class)));layout.addView(stop);
        ScrollView scroll=new ScrollView(this);scroll.addView(layout);setContentView(scroll);
    }
    void start(){
        String address=mac.getText().toString().trim().toUpperCase(Locale.ROOT),token=key.getText().toString().trim();
        if(!BluetoothAdapter.checkBluetoothAddress(address)||!token.matches("[a-f0-9]{48}")){
            Toast.makeText(this,"Check address and 48-character bridge key",Toast.LENGTH_LONG).show();return;
        }
        prefs.edit().putString("mac",address).putString("key",token).apply();
        ArrayList<String> missing=new ArrayList<>();
        if(Build.VERSION.SDK_INT>=31&&checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.BLUETOOTH_CONNECT);
        if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)missing.add(Manifest.permission.POST_NOTIFICATIONS);
        if(!missing.isEmpty()){requestPermissions(missing.toArray(new String[0]),1);return;}
        launch();
    }
    void launch(){stopService(new Intent(this,BridgeService.class));startForegroundService(new Intent(this,BridgeService.class));}
    @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] results){
        super.onRequestPermissionsResult(request,permissions,results);
        if(request==1&&(Build.VERSION.SDK_INT<31||checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)==PackageManager.PERMISSION_GRANTED))launch();
    }
}
