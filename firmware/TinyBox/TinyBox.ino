// TinyBox: TinyZero ASM2021 + TinyScreen ASD2131.
#ifndef TINYBOX_USE_BLE
#define TINYBOX_USE_BLE 1
#endif
#include <SPI.h>
#include <Wire.h>
#if TINYBOX_USE_BLE
#include <STBLE.h>
#endif
#include <TinyScreen.h>
#include <string.h>
#include "Frame.h"
#include "GifAnimation.h"
#include "WidgetLayout.h"
#include "CompactFont.h"
#include "RenderPlan.h"
#define BLE_DEBUG false
#define SerialMonitorInterface SerialUSB
#if TINYBOX_USE_BLE
#define PIPE_UART_OVER_BTLE_UART_TX_TX 0
uint8_t ble_rx_buffer[21], ble_rx_buffer_len=0;
extern volatile uint8_t set_connectable;
extern int connected;
#endif
uint8_t ble_connection_state=0;
TinyScreen display(TinyScreenDefault);
Frame frame;
Frame drawnFrame;
bool drawnValid = false, drawnConnected = false;
int drawnBattery = -1;
FrameReceiver receiver;
GifClock gifClock;
bool gifBrightness = false;
char deviceId[9];
int battery=-1;
bool dirty=true, lastConnected=false, displayedMusic=false;
int musicX=-1, musicY=-1;
uint32_t lastMusicDraw=0;
bool receivedPartial=false, acknowledgeFrame=false;
uint32_t lastPacket=0,lastDraw=0,lastBattery=0,lastButtonChange=0,nextAdvertise=0;
uint8_t rawButtons=0,stableButtons=0;
#if !TINYBOX_USE_BLE
char usbLine[21];
uint8_t usbLength = 0;
bool usbOverflow = false;
#endif

void initDeviceId() {
  // SAM D21 factory serial words. Advertise a short derived ID for reconnects.
  const uintptr_t addresses[] = {0x0080A00C, 0x0080A040, 0x0080A044, 0x0080A048};
  uint32_t id = 2166136261UL;
  for (uintptr_t address : addresses) {
    uint32_t word = *reinterpret_cast<const volatile uint32_t *>(address);
    for (uint8_t i = 0; i < 4; ++i) {
      id = (id ^ (word & 0xff)) * 16777619UL;
      word >>= 8;
    }
  }
  snprintf(deviceId, sizeof(deviceId), "%08lX", static_cast<unsigned long>(id));
}

void pollBle() {
#if TINYBOX_USE_BLE
  HCI_Process();
  ble_connection_state = connected;
  const uint32_t now = millis();
  if (!set_connectable || (nextAdvertise && static_cast<int32_t>(now - nextAdvertise) < 0)) return;

  char name[18] = {AD_TYPE_COMPLETE_LOCAL_NAME};
  snprintf(name + 1, sizeof(name) - 1, "TinyBox-%s", deviceId);
  hci_le_set_scan_resp_data(0, nullptr);
  const tBleStatus status = aci_gap_set_discoverable(
      ADV_IND, 80, 160, STATIC_RANDOM_ADDR, NO_WHITE_LIST_USE,
      strlen(name), name, 0, nullptr, 0, 0);
  if (status == BLE_STATUS_SUCCESS) {
    set_connectable = 0;
    nextAdvertise = 0;
  } else {
    nextAdvertise = now + 1000;
  }
#else
  ble_connection_state = SerialUSB.dtr();
#endif
}

void showWaiting(const char *message) {
  frame = Frame{};
  snprintf(frame.title, sizeof(frame.title), "%s", message);
  snprintf(frame.subtitle, sizeof(frame.subtitle), "ID: %s", deviceId);
  dirty = true;
}
void sampleBattery(){
  const int previousBattery = battery;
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
#if TINYBOX_USE_BLE
  SerialUSB.print("Battery V: ");SerialUSB.println(v,2);
#endif
  if (battery != previousBattery) dirty=true;
}
void lineAt(int x,int y,const char *s,uint8_t color){
  display.fontColor(color,TS_8b_Black);display.setCursor(x,y);display.print(s);
}

void largeLine(int y, const char *text) {
  char fitted[19];
  snprintf(fitted, sizeof(fitted), "%s", text);
  size_t length = strlen(fitted);
  for (size_t i = 0; i < length; ++i) {
    if (fitted[i] < ' ' || fitted[i] > '~') fitted[i] = '?';
  }
  display.setFont(liberationSansNarrow_14ptFontInfo);
  while (length && display.getPrintWidth(fitted) > 94) fitted[--length] = '\0';
  if (length < strlen(text) && length > 3) {
    fitted[length - 3] = '.';
    fitted[length - 2] = '.';
    fitted[length - 1] = '.';
    while (length > 3 && display.getPrintWidth(fitted) > 94) {
      --length;
      fitted[length - 3] = '.';
      fitted[length - 2] = '.';
      fitted[length - 1] = '.';
      fitted[length] = '\0';
    }
  }
  lineAt(0, y, fitted, TS_8b_White);
  display.setFont(thinPixel7_10ptFontInfo);
}

void drawPageIcon(const char *page) {
  // Each byte represents eight pixels in one row of the OLED icon.
  static const uint8_t clock[] = {0x3c, 0x42, 0x89, 0x89, 0x8d, 0x81, 0x42, 0x3c};
  static const uint8_t music[] = {0x06, 0x07, 0x05, 0x04, 0x04, 0x3c, 0x7c, 0x38};
  static const uint8_t code[] = {0x00, 0x02, 0x24, 0x46, 0x81, 0x62, 0x44, 0x00};
  static const uint8_t chip[] = {0x24, 0x7e, 0x42, 0xdb, 0xdb, 0x42, 0x7e, 0x24};
  static const uint8_t pulse[] = {0x00, 0x10, 0x10, 0x29, 0xd6, 0x44, 0x00, 0x00};
  static const uint8_t link[] = {0x10, 0x18, 0x54, 0x38, 0x38, 0x54, 0x18, 0x10};
  const uint8_t *rows = pulse;
  uint8_t color = TS_8b_Green;
  if (!ble_connection_state) {
    rows = link;
    color = TS_8b_Yellow;
  } else if (strcmp(page, "CLOCK") == 0) rows = clock;
  else if (strcmp(page, "SPOTIFY") == 0) rows = music;
  else if (strcmp(page, "CODEX") == 0) rows = code;
  else if (strcmp(page, "HOST") == 0) rows = chip;

  uint8_t pixels[64];
  for (uint8_t row = 0; row < 8; ++row) {
    for (uint8_t column = 0; column < 8; ++column) {
      pixels[8 * row + column] = (rows[row] & (0x80 >> column)) ? color : TS_8b_Black;
    }
  }
  display.setX(0, 7);
  display.setY(1, 8);
  display.startData();
  display.writeBuffer(pixels, sizeof(pixels));
  display.endTransfer();
}

// Small, region-aware renderers; no framebuffer and no image data over BLE.
void fittedLine(int x, int y, int width, const char *value, uint8_t color, bool large = false);
void fittedLine(int x, int y, int width, const char *value, uint8_t color, bool large) {
  char text[19];
  snprintf(text, sizeof(text), "%s", value);
  for (size_t i = 0; text[i]; ++i) if (text[i] < ' ' || text[i] > '~') text[i] = '?';
  if (large) display.setFont(liberationSansNarrow_14ptFontInfo);
  else display.setFont(thinPixel7_10ptFontInfo);
  size_t n = strlen(text);
  while (n && display.getPrintWidth(text) > width) text[--n] = '\0';
  lineAt(x, y, text, color);
  display.setFont(thinPixel7_10ptFontInfo);
}

void compactLine(int x, int y, int width, const char *value, uint8_t color) {
  if (width <= 0 || width > 96 || x < 0 || x + width > 96 || y < 0 || y + 5 > 64) return;
  size_t count = compactChars(width, strlen(value));
  if (!count) return;
  const size_t pixelsWide = count * 4 - 1;
  uint8_t pixels[96 * 5] = {};
  for (size_t i = 0; i < count; ++i) {
    for (uint8_t row = 0; row < 5; ++row) {
      for (uint8_t col = 0; col < 3; ++col) {
        if (compactPixel(value[i], col, row)) pixels[row * pixelsWide + i * 4 + col] = color;
      }
    }
  }
  display.setX(x, x + pixelsWide - 1); display.setY(y, y + 4);
  display.startData(); display.writeBuffer(pixels, pixelsWide * 5); display.endTransfer();
}

void batteryAt() {
  char value[8];
  if (battery < 0) strcpy(value, "--%");
  else snprintf(value, sizeof(value), "%d%%", battery);
  fittedLine(67, 0, 29, value, TS_8b_White);
}

void gauge(int x, int y, int width, int value, uint8_t color) {
  if (value < 0 || width < 1) return;
  display.drawRect(x, y, width, 3, TSRectangleFilled, TS_8b_Gray);
  int filled = width * value / 100;
  if (filled > 0) display.drawRect(x, y, filled, 3, TSRectangleFilled, color);
}

void weatherGraphic(int x, int y, uint8_t kind) {
  // 16x16 RGB332 sprite drawn directly, with sun/cloud/rain/snow/storm variants.
  uint8_t pixels[256] = {};
  for (int py = 0; py < 16; ++py) {
    for (int px = 0; px < 16; ++px) {
      uint8_t color = TS_8b_Black;
      int dx = px - 5, dy = py - 5;
      if (kind == 1 || kind == 2) {
        if (dx * dx + dy * dy <= 13 || (px == 5 && (py == 0 || py == 10)) ||
            (py == 5 && (px == 0 || px == 10))) color = TS_8b_Yellow;
      }
      if (kind >= 2 && kind <= 6) {
        int ax = px - 6, ay = py - 7, bx = px - 11, by = py - 8;
        if (ax * ax + ay * ay <= 16 || bx * bx + by * by <= 9 ||
            (px >= 2 && px <= 14 && py >= 8 && py <= 11)) color = TS_8b_White;
        if (py >= 12 && kind == 4 && (px + py) % 4 == 0) color = 0x1f;
        if (py >= 12 && kind == 5 && px % 5 == 0) color = TS_8b_White;
        if (kind == 6 && py >= 11 && px == (py < 14 ? 8 : 6)) color = TS_8b_Yellow;
      }
      if (kind == 0 && (px == 7 || py == 7) && px >= 4 && px <= 10 && py >= 4 && py <= 10) color = TS_8b_Gray;
      pixels[py * 16 + px] = color;
    }
  }
  display.setX(x, x + 15); display.setY(y, y + 15);
  display.startData(); display.writeBuffer(pixels, sizeof(pixels)); display.endTransfer();
}

void musicGraphic(int x, int y, bool playing) {
  musicX = x; musicY = y;
  const int bars[] = {5, 12, 8, 15, 6, 10, 4, 13};
  unsigned int phase = millis() / 180;
  display.drawRect(x, y, 16, 16, TSRectangleFilled, TS_8b_Black);
  for (int i = 0; i < 5; ++i) {
    int height = playing ? bars[(phase + i * 3) % 8] : 3;
    display.drawRect(x + i * 3, y + 16 - height, 2, height, TSRectangleFilled, TS_8b_Green);
  }
}

const char *widgetLabel(const char *code) {
  if (!strcmp(code,"CL")) return "CLOCK";
  if (!strcmp(code,"WE")) return "WEATHER";
  if (!strcmp(code,"SP")) return "SPOTIFY";
  if (!strcmp(code,"HO")) return "HOST";
  if (!strcmp(code,"CP")) return "CPU";
  if (!strcmp(code,"RA")) return "RAM";
  if (!strcmp(code,"CX")) return "CODEX";
  if (!strcmp(code,"CA")) return "CLAUDE";
  if (!strcmp(code,"AG")) return "AGENTS";
  if (!strcmp(code,"RN")) return "RAIN";
  return "STATUS";
}

void drawCompact(const char *code, const char *mainText, const char *aux,
                 int x, int y, int width, int height, int headingWidth) {
  bool weather = !strcmp(code, "WE");
  bool music = !strcmp(code, "SP");
  bool vertical = height == 64;
  uint8_t icon = 0;
  if (weather && aux[0] >= '0' && aux[0] <= '6') {
    icon = aux[0] - '0';
    ++aux;
  }
  compactLine(x + 2, y + 1, headingWidth, widgetLabel(code), TS_8b_Green);
  int textX = x + 2;
  int mainY = y + (vertical ? 22 : 10);
  int auxY = y + (vertical ? 42 : 22);
  if (weather || music) {
    int iconX = vertical ? x + (width - 16) / 2 : x + 2;
    int iconY = y + (vertical ? 10 : 14);
    if (weather) weatherGraphic(iconX, iconY, icon);
    else musicGraphic(iconX, iconY, frame.playing);
    if (vertical) { mainY = y + 29; auxY = y + 42; }
    else textX = x + 21;
  }
  int remaining = x + width - textX - 2;
  fittedLine(textX, mainY, remaining, mainText, TS_8b_White);
  if (aux[0]) compactLine(textX, auxY, remaining, aux, TS_8b_White);
  int value = music ? frame.progress : percentIn(mainText);
  if (vertical && value >= 0) gauge(x + 3, y + 59, width - 6, value, TS_8b_Green);
  if (!vertical && music) gauge(x + 21, y + 29, width - 23, frame.progress, TS_8b_Green);
}

void drawSplit(const WidgetLayout &layout) {
  char first[9], second[9];
  splitAux(frame.detail, first, second);
  bool horizontal = layout.mode == 'H';
  drawCompact(layout.first, frame.title, first, 0, 0, horizontal ? 96 : 48,
              horizontal ? 32 : 64, horizontal ? (layout.battery ? 63 : 92) : 44);
  drawCompact(layout.second, frame.subtitle, second, horizontal ? 0 : 48,
              horizontal ? 32 : 0, horizontal ? 96 : 48,
              horizontal ? 32 : 64, horizontal ? 92 : (layout.battery ? 16 : 44));
  if (horizontal) display.drawRect(0, 31, 96, 1, TSRectangleFilled, TS_8b_Gray);
  else display.drawRect(47, 0, 1, 64, TSRectangleFilled, TS_8b_Gray);
  if (layout.battery) batteryAt();
  displayedMusic = !strcmp(layout.first, "SP") || !strcmp(layout.second, "SP");
}

void drawUI(){
  musicX = musicY = -1;
  display.clearScreen();
  WidgetLayout layout;
  if (decodeSplit(frame.header, layout)) {
    drawSplit(layout);
    dirty = false;
    return;
  }
  bool showBattery;
  const char *header = fullHeader(frame.header, showBattery);
  drawPageIcon(header);
  char heading[sizeof(frame.header)];
  snprintf(heading, sizeof(heading), "%s", ble_connection_state ? header : "WAIT");
  size_t length = strlen(heading);
  for (size_t i = 0; i < length; ++i) {
    if (heading[i] < ' ' || heading[i] > '~') heading[i] = '?';
  }
  while (length && display.getPrintWidth(heading) > (showBattery ? 56 : 84)) heading[--length] = '\0';
  lineAt(10,0,heading,TS_8b_Green);
  if (showBattery) batteryAt();
  displayedMusic = strcmp(header, "SPOTIFY") == 0;
  if (!strcmp(header, "WEATHER") || !strcmp(header, "RAIN")) {
    weatherGraphic(2, 14, weatherIcon(frame.progress));
    fittedLine(22, 12, 74, frame.title, TS_8b_White, true);
    fittedLine(2, 33, 92, frame.subtitle, TS_8b_White);
    fittedLine(2, 48, 92, frame.detail, TS_8b_White);
  } else if (displayedMusic) {
    musicGraphic(2, 14, frame.playing);
    fittedLine(22, 12, 74, frame.title, TS_8b_White, true);
    fittedLine(2, 30, 92, frame.subtitle, TS_8b_White, true);
    fittedLine(2, 48, 92, frame.detail, TS_8b_White);
    gauge(1, 60, 94, frame.progress, TS_8b_Green);
  } else if (!strcmp(header, "HOST") || !strcmp(header, "CODEX")) {
    bool host = !strcmp(header, "HOST");
    fittedLine(2, 12, 92, frame.title, TS_8b_White, host);
    gauge(2, host ? 27 : 23, 92, percentIn(frame.title), TS_8b_Green);
    fittedLine(2, host ? 35 : 29, 92, frame.subtitle, TS_8b_White, host);
    gauge(2, host ? 51 : 40, 92, percentIn(frame.subtitle), TS_8b_Green);
    if (!host || frame.detail[0]) fittedLine(2, host ? 54 : 50, 92, frame.detail, TS_8b_White);
  } else {
    largeLine(12, frame.title);
    largeLine(30, frame.subtitle);
    fittedLine(0, 49, 96, frame.detail, TS_8b_White);
    if (!strcmp(header, "CPU") || !strcmp(header, "RAM"))
      gauge(2, 60, 92, percentIn(frame.title), TS_8b_Green);
  }
  dirty=false;
}

// The display controller supports rectangular writes. Keep the existing
// complete BLE frames, but only repaint regions that changed on music pages.
void renderUI() {
  const RenderPlan plan = planRender(drawnFrame, frame, drawnValid, drawnConnected,
                                     ble_connection_state != 0, drawnBattery, battery);
  if (plan.full) {
    drawUI();
  } else {
    WidgetLayout layout;
    const bool split = decodeSplit(frame.header, layout);
    if (!split) {
      if (plan.title) {
        display.drawRect(22, 12, 74, 18, TSRectangleFilled, TS_8b_Black);
        fittedLine(22, 12, 74, frame.title, TS_8b_White, true);
      }
      if (plan.subtitle) {
        display.drawRect(2, 30, 92, 18, TSRectangleFilled, TS_8b_Black);
        fittedLine(2, 30, 92, frame.subtitle, TS_8b_White, true);
      }
      if (plan.detail) {
        display.drawRect(2, 48, 92, 10, TSRectangleFilled, TS_8b_Black);
        fittedLine(2, 48, 92, frame.detail, TS_8b_White);
      }
      if (plan.progress) gauge(1, 60, 94, frame.progress, TS_8b_Green);
    } else {
      const bool horizontal = layout.mode == 'H';
      const bool firstMusic = !strcmp(layout.first, "SP");
      const int musicXPos = horizontal || firstMusic ? 0 : 48;
      const int musicYPos = horizontal && !firstMusic ? 32 : 0;
      const int textX = musicXPos + (horizontal ? 21 : 2);
      const int textWidth = horizontal ? 73 : 44;
      const int mainY = musicYPos + (horizontal ? 10 : 29);
      const int auxY = musicYPos + (horizontal ? 22 : 42);
      char first[9], second[9];
      splitAux(frame.detail, first, second);
      if (plan.title) {
        display.drawRect(textX, mainY, textWidth, 10, TSRectangleFilled, TS_8b_Black);
        fittedLine(textX, mainY, textWidth, firstMusic ? frame.title : frame.subtitle, TS_8b_White);
      }
      if (plan.detail) {
        display.drawRect(textX, auxY, textWidth, 5, TSRectangleFilled, TS_8b_Black);
        compactLine(textX, auxY, textWidth, firstMusic ? first : second, TS_8b_White);
      }
      if (plan.progress) {
        if (horizontal) {
          gauge(musicXPos + 21, musicYPos + 29, 73, frame.progress, TS_8b_Green);
          // The bottom row of the top gauge shares the layout divider.
          if (firstMusic) display.drawRect(21, 31, 73, 1, TSRectangleFilled, TS_8b_Gray);
        } else gauge(musicXPos + 3, musicYPos + 59, 42, frame.progress, TS_8b_Green);
      }
      if (plan.otherWidget) {
        // Preserve the divider while clearing the other widget's old contents.
        const int otherX = horizontal || !firstMusic ? 0 : 48;
        const int otherY = horizontal && firstMusic ? 32 : 0;
        display.drawRect(otherX, otherY, horizontal ? 96 : (otherX ? 48 : 47),
                         horizontal ? (otherY ? 32 : 31) : 64, TSRectangleFilled, TS_8b_Black);
        drawCompact(firstMusic ? layout.second : layout.first,
                    firstMusic ? frame.subtitle : frame.title, firstMusic ? second : first,
                    otherX, otherY, horizontal ? 96 : 48, horizontal ? 32 : 64,
                    horizontal ? (otherY ? 92 : (layout.battery ? 63 : 92))
                               : (otherX && layout.battery ? 16 : 44));
        // A top/right widget redraw can erase the battery indicator.
        if (layout.battery && otherY == 0 && (horizontal || otherX == 48)) {
          batteryAt();
        }
      }
    }
    if (plan.playing && musicX >= 0) musicGraphic(musicX, musicY, frame.playing);
    if (plan.battery) {
      display.drawRect(67, 0, 29, 10, TSRectangleFilled, TS_8b_Black);
      batteryAt();
    }
    dirty = false;
  }
  drawnFrame = frame;
  drawnBattery = battery;
  drawnConnected = ble_connection_state != 0;
  drawnValid = true;
}
void drawGifFrame(size_t index) {
#ifdef TINYBOX_CUSTOM_GIF
  display.setX(0, 95);
  display.setY(0, 63);
  display.startData();
  // The TinyScreen library accepts a mutable pointer but only transmits bytes.
  display.writeBuffer(const_cast<uint8_t *>(gifFrames[index]), 96 * 64);
  display.endTransfer();
#else
  // Built-in bouncing pixel demo, no full-screen frame buffer or external art.
  const int x = 4 + 12 * (index <= 4 ? index : 8 - index);
  display.clearScreen();
  display.drawRect(x, 25, 12, 12, TSRectangleFilled, TS_8b_Green);
#endif
}

void sendCommand(const char *cmd){
  if(!ble_connection_state)return;
#if TINYBOX_USE_BLE
  uint8_t b[20];size_t n=strlen(cmd);memcpy(b,cmd,n+1);
  if(!lib_aci_send_data(PIPE_UART_OVER_BTLE_UART_TX_TX,b,n+1))SerialUSB.println("BLE send failed");
#else
  SerialUSB.println(cmd);
#endif
}
void setup(){
  SerialUSB.begin(115200);Wire.begin();display.begin();display.setBrightness(5);
  display.setFont(thinPixel7_10ptFontInfo);analogReadResolution(12);pinMode(A4,INPUT);
  initDeviceId();
  showWaiting("Waiting for host");
  sampleBattery();renderUI();
#if TINYBOX_USE_BLE
  BLEsetup();
  // STBLE's ISR performs SPI transfers. HCI_Process and HCI requests poll
  // the same IRQ line, so leave transfers on the main loop with OLED access.
  detachInterrupt(digitalPinToInterrupt(BNRG_SPI_EXTI_PIN));
#endif
}
void loop(){
  pollBle();
  uint32_t now=millis();bool linkUp=ble_connection_state!=0;
  if(linkUp!=lastConnected){
    lastConnected=linkUp;
    receiver.reset();
    receivedPartial = acknowledgeFrame = false;
    showWaiting(linkUp?"Waiting for host":"Disconnected");
    lastPacket=now;
#if TINYBOX_USE_BLE
    if (!linkUp) ble_rx_buffer_len = 0;
#else
    usbLength = 0;
    usbOverflow = false;
#endif
  }
#if TINYBOX_USE_BLE
  if (ble_rx_buffer_len) {
    if (linkUp) {
      receivedPartial = true;
      if (receiver.receive(ble_rx_buffer, ble_rx_buffer_len, now, frame)) {
        lastPacket = now;
        receivedPartial = false;
        acknowledgeFrame = dirty = true;
      }
    }
    ble_rx_buffer_len = 0;
  }
#else
  while (linkUp && SerialUSB.available()) {
    const int byte = SerialUSB.read();
    if (byte == '\r') continue;
    if (byte == '\n') {
      if (!usbOverflow && usbLength) {
        usbLine[usbLength] = '\0';
        if (!strcmp(usbLine, "HELLO:TINYBOX")) {
          receiver.reset();
          SerialUSB.println("TINYBOX:USB:1");
        } else {
          receivedPartial = true;
          if (receiver.receive(reinterpret_cast<const uint8_t *>(usbLine), usbLength, now, frame)) {
            lastPacket = now;
            receivedPartial = false;
            acknowledgeFrame = dirty = true;
          }
        }
      } else if (usbOverflow) {
        receiver.reset();
        receivedPartial = true;
      }
      usbLength = 0;
      usbOverflow = false;
    } else if (!usbOverflow) {
      if (usbLength < sizeof(usbLine) - 1) usbLine[usbLength++] = static_cast<char>(byte);
      else usbOverflow = true;
    }
  }
#endif
  if (linkUp && now - lastPacket > 30000) {
    if (strcmp(frame.title, "No bridge data") != 0) {
      receiver.reset();
      showWaiting("No bridge data");
      acknowledgeFrame = false;
    }
#if TINYBOX_USE_BLE
    const char *problem = receivedPartial ? "Partial frames" : "No BLE writes";
#else
    const char *problem = receivedPartial ? "Partial frames" : "No host data";
#endif
    if (strcmp(frame.detail, problem) != 0) {
      snprintf(frame.detail, sizeof(frame.detail), "%s", problem);
#if TINYBOX_USE_BLE
      SerialUSB.println(problem);
#endif
      dirty = true;
    }
  }
  uint8_t buttons=display.getButtons();
  if(buttons!=rawButtons){rawButtons=buttons;lastButtonChange=now;}
  if(now-lastButtonChange>=35&&stableButtons!=rawButtons){
    uint8_t pressed=rawButtons&~stableButtons;stableButtons=rawButtons;
    if(pressed&TSButtonUpperLeft)sendCommand("BTN_UL");
    else if(pressed&TSButtonLowerLeft)sendCommand("BTN_LL");
    else if(pressed&TSButtonUpperRight)sendCommand("BTN_UR");
    else if(pressed&TSButtonLowerRight)sendCommand("BTN_LR");
  }
  if(now-lastBattery>=15000){lastBattery=now;sampleBattery();}
  const bool gifActive = linkUp && strcmp(frame.header, "GIF") == 0 &&
                         strcmp(frame.title, "Animation") == 0;
  if (gifActive != gifBrightness) {
    display.setBrightness(gifActive ? 10 : 5);
    gifBrightness = gifActive;
    dirty = true;
  }
  if (gifClock.update(gifActive, now, gifDurations, gifFrameCount)) {
    drawGifFrame(gifClock.index());
  }
  if (gifActive) {
    drawnValid = false;
    displayedMusic = false;
    musicX = musicY = -1;
    dirty = false;
    // Repeated host frames keep the page alive without restarting animation.
    if (acknowledgeFrame) {
      acknowledgeFrame = false;
      sendCommand("FRAME_OK");
    }
  } else if(dirty&&now-lastDraw>=150){
    lastDraw=now;
    renderUI();
    if (acknowledgeFrame) {
      acknowledgeFrame = false;
      sendCommand("FRAME_OK");
    }
  } else if (!dirty && musicX >= 0 && frame.playing && now - lastMusicDraw >= 180) {
    lastMusicDraw = now;
    musicGraphic(musicX, musicY, true);
  }
}
