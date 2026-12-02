#include <assert.h>
#include <string.h>
#include "../firmware/TinyBox/WidgetLayout.h"
#include "../firmware/TinyBox/CompactFont.h"
#include "../firmware/TinyBox/Frame.h"

int main() {
  assert(compactChars(44, 20) == 11 && compactChars(3, 1) == 1);
  assert(compactGlyph('a') == compactGlyph('A'));
  assert(compactPixel('A', 1, 0) && !compactPixel('A', 0, 0));
  assert(!compactPixel('A', 3, 0) && !compactPixel('A', 0, 5));
  WidgetLayout layout;
  assert(decodeSplit("W2H1SPWE", layout));
  assert(layout.mode == 'H' && layout.battery && !strcmp(layout.first, "SP") && !strcmp(layout.second, "WE"));
  assert(decodeSplit("W2V0CPRA", layout));
  assert(!layout.battery && layout.mode == 'V');
  assert(!decodeSplit("W2H1SPSP", layout));
  assert(!decodeSplit("W2H1ZZWE", layout));
  assert(!decodeSplit("W2H1WE", layout));
  bool battery;
  assert(!strcmp(fullHeader("W2F0WEATHER", battery), "WEATHER") && !battery);
  assert(!strcmp(fullHeader("WEATHER", battery), "WEATHER") && battery);
  char first[9], second[9];
  splitAux("Artist|2H32L25", first, second);
  assert(!strcmp(first, "Artist") && !strcmp(second, "2H32L25"));
  splitAux("123456789|abcdefghijk", first, second);
  assert(!strcmp(first, "12345678") && !strcmp(second, "abcdefgh"));
  assert(percentIn("CPU 62%") == 62 && percentIn("5h 100% left") == 100);
  assert(percentIn("Loading") == -1 && percentIn("999%") == -1);
  assert(weatherIcon(0) == 1 && weatherIcon(2) == 2 && weatherIcon(3) == 3);
  assert(weatherIcon(63) == 4 && weatherIcon(85) == 5 && weatherIcon(95) == 6 && weatherIcon(100) == 0);
  FrameReceiver receiver;
  Frame frame;
  const char *packets[] = {"H:W2H1SPWE", "T:Song", "U:29 C", "A:Artist|2H32L25", "P:1062"};
  for (unsigned int i = 0; i < 5; ++i) {
    bool done = receiver.receive(reinterpret_cast<const uint8_t *>(packets[i]), strlen(packets[i]), i * 150, frame);
    assert(done == (i == 4));
  }
  assert(frame.playing && frame.progress == 62 && decodeSplit(frame.header, layout));
}
