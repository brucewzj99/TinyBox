#include <assert.h>
#include <string.h>
#define TINYBOX_USE_BLE 0
#include "../firmware/TinyBox/TinyBox.ino"

int main() {
  SerialUSB.open = true;
  SerialUSB.input = "HELLO:TINYBOX\nH:SPOTIFY\nT:Song\nU:\nA:Artist\nP:1020\n";
  mockTime = lastBattery = 1000;
  loop();
  assert(SerialUSB.output.size() == 2 && SerialUSB.output[0] == "TINYBOX:USB:1" && SerialUSB.output[1] == "FRAME_OK");
  assert(!strcmp(frame.header, "SPOTIFY") && frame.progress == 20 && frame.playing);
  assert(display.clears == 1);

  SerialUSB.input = "H:SPOTIFY\nT:Song\nU:\nA:Artist\nP:1021\n";
  mockTime = 1500;
  loop();
  assert(frame.progress == 21 && display.clears == 1 && SerialUSB.output.back() == "FRAME_OK");

  // An oversized line cannot be skipped to complete a partially received frame.
  SerialUSB.input = "H:SPOTIFY\nT:Wrong\nU:\nA:Artist\n123456789012345678901\nP:1099\n";
  mockTime = 2000;
  loop();
  assert(!strcmp(frame.title, "Song") && frame.progress == 21);

  display.buttons = TSButtonLowerRight;
  mockTime = 2100;
  loop();
  mockTime = 2140;
  loop();
  assert(SerialUSB.output.back() == "BTN_LR");

  SerialUSB.open = false;
  mockTime = 2500;
  loop();
  assert(!ble_connection_state && !strcmp(frame.title, "Disconnected"));
}
