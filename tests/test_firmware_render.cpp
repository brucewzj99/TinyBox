#include <assert.h>
#include <string.h>
#define TINYBOX_USE_BLE 1
#include "../firmware/TinyBox/TinyBox.ino"

volatile uint8_t set_connectable = 0;
int connected = 1;

bool hasRect(int x, int y, int width, int height) {
  for (const MockRect &rect : display.rectangles)
    if (rect.x == x && rect.y == y && rect.width == width && rect.height == height) return true;
  return false;
}

int main() {
  ble_connection_state = 1;
  strcpy(frame.header, "SPOTIFY");
  strcpy(frame.title, "Song");
  strcpy(frame.detail, "Artist");
  frame.playing = true;
  frame.progress = 20;
  renderUI();
  assert(display.clears == 1);

  display.rectangles.clear();
  frame.progress = 21;
  renderUI();
  assert(display.clears == 1 && hasRect(1, 60, 94, 3));
  assert(display.rectangles.size() == 2);

  display.rectangles.clear();
  strcpy(frame.title, "New");
  frame.playing = false;
  renderUI();
  assert(display.clears == 1 && hasRect(22, 12, 74, 18) && hasRect(2, 14, 16, 16));
  assert(!hasRect(1, 60, 94, 3));

  strcpy(frame.header, "W2H1SPWE");
  strcpy(frame.title, "Song");
  strcpy(frame.subtitle, "29 C");
  strcpy(frame.detail, "Artist|1H32L25");
  renderUI();
  assert(display.clears == 2);
  display.rectangles.clear();
  frame.progress++;
  renderUI();
  assert(display.clears == 2 && hasRect(21, 29, 73, 3) && hasRect(21, 31, 73, 1));
  display.rectangles.clear();
  strcpy(frame.subtitle, "30 C");
  renderUI();
  assert(display.clears == 2 && hasRect(0, 32, 96, 32));
  assert(!hasRect(0, 0, 96, 31));

  // Repeated identical frames still receive an acknowledgement.
  display.rectangles.clear();
  mockTime = 1000;
  lastBattery = lastPacket = mockTime;
  lastConnected = true;
  dirty = acknowledgeFrame = true;
  loop();
  assert(display.clears == 2 && display.rectangles.empty());
  assert(sentCommand == "FRAME_OK");

  // The local equalizer keeps animating without a full-screen redraw.
  frame.playing = true;
  renderUI();
  display.rectangles.clear();
  mockTime = 1200;
  loop();
  assert(display.clears == 2 && hasRect(2, 14, 16, 16));

  strcpy(frame.header, "W2V1WESP");
  strcpy(frame.title, "29 C");
  strcpy(frame.subtitle, "Song");
  strcpy(frame.detail, "1H32L25|Artist");
  renderUI();
  assert(display.clears == 3);
  display.rectangles.clear();
  strcpy(frame.title, "30 C");
  renderUI();
  assert(display.clears == 3 && hasRect(0, 0, 47, 64));
  display.rectangles.clear();
  strcpy(frame.subtitle, "New song");
  renderUI();
  assert(display.clears == 3 && hasRect(50, 29, 44, 10));
  display.rectangles.clear();
  battery = 70;
  renderUI();
  assert(display.clears == 3 && hasRect(67, 0, 29, 10));
}
