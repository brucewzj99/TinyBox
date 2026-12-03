package com.tinybox.bridge;

import android.app.*;
import android.bluetooth.*;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.*;
import android.os.*;
import android.util.Log;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;

@SuppressWarnings("MissingPermission")
public class BridgeService extends Service {
    static final String TAG="TinyBox",CHANNEL="tinybox";
    static final UUID SERVICE=UUID.fromString("6e400001-b5a3-f393-e0a9-e50e24dcca9e"),
        RX=UUID.fromString("6e400002-b5a3-f393-e0a9-e50e24dcca9e"),
        TX=UUID.fromString("6e400003-b5a3-f393-e0a9-e50e24dcca9e"),
        CCC=UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");
    static final Set<String> COMMANDS=new HashSet<>(Arrays.asList("NEXT","PREV","TOGGLE","REFRESH","PAGE_NEXT","PAGE_PREV","BTN_UL","BTN_UR","BTN_LL","BTN_LR"));
    final Handler h=new Handler(Looper.getMainLooper());
    final DisplayScanner scanner = new DisplayScanner();
    final ScheduledExecutorService io=Executors.newSingleThreadScheduledExecutor();
    // Accessed only by the single I/O executor.
    ScheduledFuture<?> nextPoll;
    final ExecutorService commands = Executors.newSingleThreadExecutor();
    final Semaphore commandSlots=new Semaphore(8);
    final ArrayDeque<byte[]> queue=new ArrayDeque<>();
    BluetoothGatt gatt;BluetoothGattCharacteristic write,notify;
    volatile boolean ready=false,stopped=false;
    volatile int generation=0;
    boolean writing=false,response=true;
    boolean backendReady;
    long lastFrameAck;
    String mac, deviceName, key,status="Starting";
    final Runnable connectTask=()->connect(), timeout=()->fail("Bluetooth timeout");
    final Runnable nextTask = () -> {
        writing = false;
        next();
    };
    @Override public IBinder onBind(Intent i){return null;}
    @Override public void onCreate(){
        super.onCreate();
        NotificationManager nm=getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL,"TinyBox connection",NotificationManager.IMPORTANCE_LOW));
        SharedPreferences p=getSharedPreferences("bridge",MODE_PRIVATE);mac=p.getString("mac","");key=p.getString("key","");
        deviceName = p.getString("name", "");
        try{startForeground(42,notification());}catch(SecurityException e){Log.w(TAG,"Bluetooth permission required");stopSelf();return;}
        if(!BluetoothAdapter.checkBluetoothAddress(mac)||key.isEmpty()){stopSelf();return;}
        connect();io.execute(this::pollAndSchedule);
    }
    @Override public int onStartCommand(Intent i,int flags,int id){return START_STICKY;}
    Notification notification(){
        Intent i=new Intent(this,MainActivity.class);
        return new Notification.Builder(this,CHANNEL).setContentTitle("TinyBox").setContentText(status)
            .setSmallIcon(android.R.drawable.stat_notify_sync).setOngoing(true)
            .setContentIntent(PendingIntent.getActivity(this,0,i,PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT)).build();
    }
    void status(String s){if(stopped||s.equals(status))return;status=s;Log.i(TAG,s);getSystemService(NotificationManager.class).notify(42,notification());}
    void connect(){
        if(stopped||gatt!=null)return;
        try{
            BluetoothAdapter adapter=getSystemService(BluetoothManager.class).getAdapter();
            if(adapter==null||!adapter.isEnabled()){fail("Turn on Bluetooth");return;}
            status("Looking for TinyBox");
            ScanFilter.Builder filter = new ScanFilter.Builder();
            if (DisplayScanner.hasBoardId(deviceName)) filter.setDeviceName(deviceName);
            else filter.setDeviceAddress(mac);
            scanner.start(adapter, Collections.singletonList(filter.build()), ScanSettings.SCAN_MODE_LOW_POWER, new DisplayScanner.Listener() {
                @Override public void found(ScanResult result) {
                    scanner.stop();
                    connectDevice(result.getDevice());
                }

                @Override public void finished(String error) {
                    // Older Android versions may suspend location-based BLE scans
                    // in the background. Try the last observed address there.
                    if (Build.VERSION.SDK_INT < 31) connectDevice(adapter.getRemoteDevice(mac));
                    else fail(error == null ? "TinyBox out of range; retrying" : error);
                }
            });
        }catch(Exception e){fail("Connection error: "+e.getClass().getSimpleName());}
    }

    void connectDevice(BluetoothDevice device) {
        try {
            status("Connecting to TinyBox");
            gatt = device.connectGatt(this, false, callback, BluetoothDevice.TRANSPORT_LE);
            if (gatt == null) {
                fail("Cannot connect");
                return;
            }
            mac = device.getAddress();
            getSharedPreferences("bridge", MODE_PRIVATE).edit().putString("mac", mac).apply();
            arm(20000);
        } catch (SecurityException | IllegalArgumentException e) {
            fail("Connection error: " + e.getClass().getSimpleName());
        }
    }
    void arm(long ms){h.removeCallbacks(timeout);h.postDelayed(timeout,ms);}
    void closeGatt(){
        scanner.stop();
        backendReady = false;
        lastFrameAck = 0;
        ready=false;generation++;writing=false;queue.clear();write=null;notify=null;
        h.removeCallbacks(timeout);h.removeCallbacks(nextTask);
        BluetoothGatt old=gatt;gatt=null;
        if(old!=null){try{old.disconnect();}catch(Exception ignored){}try{old.close();}catch(Exception ignored){}}
    }
    void fail(String s){closeGatt();status(s);if(!stopped){h.removeCallbacks(connectTask);h.postDelayed(connectTask,4000);}}
    BluetoothGattCharacteristic find(BluetoothGattService s,int mask){
        for(UUID id:new UUID[]{RX,TX}){BluetoothGattCharacteristic c=s.getCharacteristic(id);if(c!=null&&(c.getProperties()&mask)!=0)return c;}return null;
    }
    final BluetoothGattCallback callback=new BluetoothGattCallback(){
        @Override public void onConnectionStateChange(BluetoothGatt g,int code,int state){h.post(()->{
            if(g!=gatt)return;
            if(code!=BluetoothGatt.GATT_SUCCESS||state==BluetoothProfile.STATE_DISCONNECTED){fail("Disconnected; retrying");return;}
            if(state==BluetoothProfile.STATE_CONNECTED){status("Discovering UART service");arm(12000);if(!g.discoverServices())fail("Service discovery failed");}
        });}
        @Override public void onServicesDiscovered(BluetoothGatt g,int code){h.post(()->{
            if(g!=gatt)return;BluetoothGattService s=g.getService(SERVICE);
            if(code!=BluetoothGatt.GATT_SUCCESS||s==null){fail("UART service missing");return;}
            write=find(s,BluetoothGattCharacteristic.PROPERTY_WRITE|BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE);
            notify=find(s,BluetoothGattCharacteristic.PROPERTY_NOTIFY);
            if(write==null||notify==null){fail("UART characteristics missing");return;}
            response=(write.getProperties()&BluetoothGattCharacteristic.PROPERTY_WRITE)!=0;
            BluetoothGattDescriptor d=notify.getDescriptor(CCC);
            if(d==null||!g.setCharacteristicNotification(notify,true)){fail("Notifications unavailable");return;}
            arm(8000);
            byte[] enable = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE;
            boolean accepted;
            if (Build.VERSION.SDK_INT >= 33) {
                accepted = g.writeDescriptor(d, enable) == BluetoothStatusCodes.SUCCESS;
            } else {
                d.setValue(enable);
                accepted = g.writeDescriptor(d);
            }
            if (!accepted) fail("Notification setup failed");
        });}
        @Override public void onDescriptorWrite(BluetoothGatt g,BluetoothGattDescriptor d,int code){h.post(()->{
            if(g!=gatt)return;if(code!=BluetoothGatt.GATT_SUCCESS){fail("Notification subscription failed");return;}
            h.removeCallbacks(timeout);ready=true;status("Bluetooth connected; waiting for data");
            if (!stopped) io.execute(BridgeService.this::pollAndSchedule);
        });}
        @Override public void onCharacteristicWrite(BluetoothGatt g,BluetoothGattCharacteristic c,int code){h.post(()->{
            if(g!=gatt||!writing||c!=write)return;
            if(code!=BluetoothGatt.GATT_SUCCESS){fail("BLE write failed");return;}
            h.removeCallbacks(timeout);h.postDelayed(nextTask,150);
        });}
        @Override public void onCharacteristicChanged(BluetoothGatt g,BluetoothGattCharacteristic c){byte[] b=c.getValue();if(b!=null)incoming(g,b.clone());}
        @Override public void onCharacteristicChanged(BluetoothGatt g,BluetoothGattCharacteristic c,byte[] b){incoming(g,b.clone());}
    };
    void incoming(BluetoothGatt g,byte[] bytes){
        String cmd=new String(bytes,StandardCharsets.US_ASCII).replace(String.valueOf((char)0),"").trim();
        h.post(()->{
            if(stopped||g!=gatt||!ready)return;
            if ("FRAME_OK".equals(cmd)) {
                lastFrameAck = SystemClock.elapsedRealtime();
                if (backendReady) status("TinyScreen confirmed update");
                return;
            }
            if(!COMMANDS.contains(cmd)||!commandSlots.tryAcquire())return;
            final int epoch=generation;
            final long expires = SystemClock.elapsedRealtime() + 8000;
            commands.execute(()->{try{
                if(stopped||!ready||epoch!=generation||SystemClock.elapsedRealtime()>=expires)return;
                JSONObject b=new JSONObject();b.put("command",cmd);request("/command",b);
                h.post(() -> {
                    if (!stopped && ready && epoch == generation) io.execute(this::pollAndSchedule);
                });
            }catch(Exception e){
                h.post(() -> {
                    if (ready && epoch == generation) {
                        status(e instanceof SocketTimeoutException ? "Command timed out; check playback" : "Backend command error");
                    }
                });
                Log.w(TAG,"Command failed: "+e.getClass().getSimpleName());
            }
            finally{commandSlots.release();}});
        });
    }
    static class BridgeKeyRejected extends IOException {}

    JSONObject request(String path,JSONObject body)throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL("http://127.0.0.1:8765"+path).openConnection();
        try{
            c.setConnectTimeout(2500);c.setReadTimeout(12000);c.setInstanceFollowRedirects(false);c.setRequestProperty("Authorization","Bearer "+key);
            if(body!=null){
                c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");
                try(OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
            }
            int statusCode = c.getResponseCode();
            if (statusCode == 401) throw new BridgeKeyRejected();
            if (statusCode == 504) throw new SocketTimeoutException("Command deadline exceeded");
            if (statusCode != 200) throw new IOException("HTTP " + statusCode);
            try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
                byte[] b=new byte[1024];int n;
                while((n=in.read(b))!=-1){out.write(b,0,n);if(out.size()>8192)throw new IOException("Response too large");}
                return new JSONObject(out.toString("UTF-8"));
            }
        }finally{c.disconnect();}
    }
    void pollAndSchedule() {
        if (nextPoll != null) nextPoll.cancel(false);
        if (stopped) return;
        long delay = poll();
        if (!stopped) {
            try {
                nextPoll = io.schedule(this::pollAndSchedule, delay, TimeUnit.MILLISECONDS);
            } catch (RejectedExecutionException ignored) {
                // Service stopped while the request was finishing.
            }
        }
    }

    long poll(){
        if(stopped||!ready)return 1000;
        final int epoch=generation;
        try{
            JSONObject data = request("/packets",null);
            long delay = Math.max(1000L, Math.min(25000L, data.optLong("next_poll_ms", 3000L)));
            JSONArray a=data.getJSONArray("packets");
            if(a.length()!=5)throw new IOException("Invalid frame length");
            ArrayList<byte[]> list=new ArrayList<>();
            for(int i=0;i<a.length();i++){
                byte[] b=a.getString(i).getBytes(StandardCharsets.US_ASCII);
                if(b.length<2||b.length>20)throw new IOException("Invalid packet");
                list.add(b);
            }
            h.post(() -> {
                if (!ready || epoch != generation) return;
                backendReady = true;
                if (writing || !queue.isEmpty()) return;
                queue.addAll(list);
                next();
            });
            return delay;
        }catch(Exception e){
            h.post(() -> {
                if (!ready || epoch != generation) return;
                backendReady = false;
                if (e instanceof BridgeKeyRejected) status("BLE connected; check bridge key");
                else if (e instanceof ConnectException) status("BLE connected; start Python backend");
                else if (e instanceof SocketTimeoutException) status("BLE connected; backend timed out");
                else status("BLE connected; backend data error");
            });
            Log.w(TAG,"Backend fetch failed: "+e.getClass().getSimpleName());
            return 3000;
        }
    }
    void next(){
        if(!ready||writing||gatt==null)return;
        byte[] b=queue.poll();
        if (b == null) {
            if (backendReady && (lastFrameAck == 0 || SystemClock.elapsedRealtime() - lastFrameAck >= 10000)) {
                status("Frames sent; no TinyScreen reply");
            }
            return;
        }
        try{
            writing=true;
            int type = response ? BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT : BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE;
            boolean accepted;
            if (Build.VERSION.SDK_INT >= 33) {
                accepted = gatt.writeCharacteristic(write, b, type) == BluetoothStatusCodes.SUCCESS;
            } else {
                write.setWriteType(type);
                write.setValue(b);
                accepted = gatt.writeCharacteristic(write);
            }
            if (!accepted) {
                fail("BLE write rejected");
                return;
            }
            arm(5000);
        }catch(Exception e){fail("BLE write error");}
    }
    @Override public void onDestroy(){stopped=true;h.removeCallbacksAndMessages(null);closeGatt();commands.shutdownNow();io.shutdownNow();stopForeground(STOP_FOREGROUND_REMOVE);super.onDestroy();}
}
