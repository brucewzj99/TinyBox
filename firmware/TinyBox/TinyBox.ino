// TinyBox: TinyZero ASM2021 + TinyScreen ASD2131 + ST BLE ASD2116.
// Place the manufacturer's UART.ino beside this sketch (see README).
#include <SPI.h>
#include <Wire.h>
#include <STBLE.h>
#include <TinyScreen.h>
#include <stdlib.h>
#include <string.h>
#define BLE_DEBUG false
#define SerialMonitorInterface SerialUSB
#define PIPE_UART_OVER_BTLE_UART_TX_TX 0
uint8_t ble_rx_buffer[21], ble_rx_buffer_len=0, ble_connection_state=0;
TinyScreen display(TinyScreenDefault);
char header[19]="TINYBOX", title[19]="Waiting for host", subtitle[19]="", detail[19]="";
int progress=0, battery=-1;
bool playing=false, dirty=true, lastConnected=false;
uint32_t lastPacket=0,lastDraw=0,lastBattery=0,lastButtonChange=0;
uint8_t rawButtons=0,stableButtons=0;
void copyText(char *dest,const char *src){snprintf(dest,19,"%s",src);}
void sampleBattery(){
  analogRead(A4);
  uint32_t sum=0;
  for(int i=0;i<16;i++)sum+=analogRead(A4);
  float v=(sum/16.0f)*6.6f/4095.0f;
  const float volts[]={3.30,3.50,3.65,3.75,3.80,3.85,3.95,4.10,4.20};
  const int pct[]={0,5,10,25,40,55,75,90,100};
  battery=-1;
  if(v>=2.9f&&v<=4.35f){
    battery=0;
    for(int i=1;i<9;i++){
      if(v>=volts[i])battery=pct[i];
      else if(v>=volts[i-1]){
        battery=pct[i-1]+int((v-volts[i-1])*(pct[i]-pct[i-1])/(volts[i]-volts[i-1]));
        break;
      }else break;
    }
  }
  SerialUSB.print("Battery V: ");SerialUSB.println(v,2);dirty=true;
}
void lineAt(int x,int y,const char *s,uint8_t color){
  display.fontColor(color,TS_8b_Black);display.setCursor(x,y);display.print(s);
}
void drawUI(){
  display.clearScreen();
  lineAt(0,0,ble_connection_state?header:"BLE WAIT",TS_8b_Green);
  char b[8];if(battery<0)strcpy(b,"--%");else snprintf(b,sizeof(b),"%d%%",battery);
  lineAt(67,0,b,TS_8b_White);
  lineAt(0,13,title,TS_8b_White);
  lineAt(0,24,subtitle,TS_8b_White);
  lineAt(0,35,detail,TS_8b_White);
  if(strcmp(header,"SPOTIFY")==0){
    display.drawRect(1,47,94,4,TSRectangleFilled,TS_8b_Gray);
    if(progress>0)display.drawRect(1,47,94*progress/100,4,TSRectangleFilled,TS_8b_Green);
    lineAt(0,54,"<",TS_8b_White);lineAt(19,54,playing?"PAUSE":"PLAY",TS_8b_Green);lineAt(85,54,">",TS_8b_White);
  }else lineAt(0,54,"<  PAGE  >",TS_8b_Gray);
  dirty=false;
}
void receivePacket(){
  if(!ble_rx_buffer_len)return;
  char msg[21];size_t n=min((size_t)ble_rx_buffer_len,(size_t)20);
  memcpy(msg,ble_rx_buffer,n);msg[n]=0;ble_rx_buffer_len=0;
  if(n<2||msg[1]!=':')return;
  char *v=msg+2;
  switch(msg[0]){
    case 'H':copyText(header,v);break;
    case 'T':copyText(title,v);break;
    case 'U':copyText(subtitle,v);break;
    case 'A':copyText(detail,v);break;
    case 'P':if(strlen(v)<4)return;playing=*v=='1';progress=constrain(atoi(v+1),0,100);dirty=true;break;
    default:return;
  }
  lastPacket=millis();
}
void sendCommand(const char *cmd){
  if(!ble_connection_state)return;
  uint8_t b[20];size_t n=strlen(cmd);memcpy(b,cmd,n+1);
  if(!lib_aci_send_data(PIPE_UART_OVER_BTLE_UART_TX_TX,b,n+1))SerialUSB.println("BLE send failed");
}
void setup(){
  SerialUSB.begin(9600);Wire.begin();display.begin();display.setBrightness(5);
  display.setFont(thinPixel7_10ptFontInfo);analogReadResolution(12);pinMode(A4,INPUT);
  sampleBattery();drawUI();BLEsetup();
}
void loop(){
  aci_loop();
  uint32_t now=millis();bool connected=ble_connection_state!=0;
  if(connected!=lastConnected){
    lastConnected=connected;copyText(header,"TINYBOX");copyText(title,connected?"Waiting for host":"Disconnected");
    subtitle[0]=detail[0]=0;progress=0;playing=false;lastPacket=now;dirty=true;
  }
  receivePacket();
  if(connected&&now-lastPacket>30000&&strcmp(title,"No bridge data")!=0){
    copyText(header,"TINYBOX");copyText(title,"No bridge data");subtitle[0]=detail[0]=0;dirty=true;
  }
  uint8_t buttons=display.getButtons();
  if(buttons!=rawButtons){rawButtons=buttons;lastButtonChange=now;}
  if(now-lastButtonChange>=35&&stableButtons!=rawButtons){
    uint8_t pressed=rawButtons&~stableButtons;stableButtons=rawButtons;
    bool music=strcmp(header,"SPOTIFY")==0;
    if(pressed&TSButtonUpperLeft)sendCommand(music?"PREV":"PAGE_PREV");
    else if(pressed&TSButtonLowerLeft)sendCommand(music?"TOGGLE":"REFRESH");
    else if(pressed&TSButtonUpperRight)sendCommand(music?"NEXT":"PAGE_NEXT");
    else if(pressed&TSButtonLowerRight)sendCommand("PAGE_NEXT");
  }
  if(now-lastBattery>=15000){lastBattery=now;sampleBattery();}
  if(dirty&&now-lastDraw>=150){lastDraw=now;drawUI();}
}
