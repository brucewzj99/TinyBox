#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string>
#include <vector>

struct MockRect { int x, y, width, height; };
struct MockSerial {
  bool open = false;
  std::string input;
  std::vector<std::string> output;
  void begin(int) {}
  void print(const char *) {}
  void println(const char *value) { output.push_back(value); }
  void println(float, int) {}
  bool dtr() { return open; }
  int available() { return static_cast<int>(input.size()); }
  int read() { int value = static_cast<unsigned char>(input[0]); input.erase(0, 1); return value; }
};
static MockSerial SerialUSB;
static uint32_t mockTime = 0;
inline uint32_t millis() { return mockTime; }
inline int analogRead(int) { return 0; }
inline void analogReadResolution(int) {}
inline void pinMode(int, int) {}
inline int digitalPinToInterrupt(int value) { return value; }
inline void detachInterrupt(int) {}
const int A4 = 0, INPUT = 0;
const int TinyScreenDefault = 0, TSRectangleFilled = 1;
const uint8_t TS_8b_Black = 0, TS_8b_White = 1, TS_8b_Green = 2, TS_8b_Yellow = 3, TS_8b_Gray = 4;
const int TSButtonUpperLeft = 1, TSButtonUpperRight = 2, TSButtonLowerLeft = 4, TSButtonLowerRight = 8;
struct MockFont {};
static MockFont liberationSansNarrow_14ptFontInfo, thinPixel7_10ptFontInfo;
struct TinyScreen {
  explicit TinyScreen(int) {}
  int clears = 0;
  int buttons = 0;
  std::vector<MockRect> rectangles;
  void begin() {}
  void setBrightness(int) {}
  void setFont(const MockFont &) {}
  void fontColor(int, int) {}
  void setCursor(int, int) {}
  void print(const char *) {}
  int getPrintWidth(const char *s) { int n = 0; while (*s++) ++n; return n * 4; }
  void setX(int, int) {}
  void setY(int, int) {}
  void startData() {}
  void writeBuffer(uint8_t *, size_t) {}
  void endTransfer() {}
  void clearScreen() { ++clears; }
  void drawRect(int x, int y, int width, int height, int, int) { rectangles.push_back({x, y, width, height}); }
  int getButtons() { return buttons; }
};
