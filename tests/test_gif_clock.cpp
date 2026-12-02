#include <assert.h>
#include "../firmware/TinyBox/GifAnimation.h"

int main() {
  GifClock clock;
  const uint16_t durations[] = {100, 200};
  assert(!clock.update(false, 0, durations, 2));
  assert(clock.update(true, 10, durations, 2));
  assert(clock.index() == 0);
  assert(!clock.update(true, 109, durations, 2));
  assert(clock.update(true, 110, durations, 2));
  assert(clock.index() == 1);
  assert(!clock.update(true, 200, durations, 2));
  assert(clock.update(true, 310, durations, 2));
  assert(clock.index() == 0);
  assert(!clock.update(false, 311, durations, 2));
  assert(clock.update(true, 320, durations, 2));
  assert(clock.index() == 0);
  assert(!clock.update(false, 321, durations, 2));
  assert(clock.update(true, UINT32_MAX - 49, durations, 2));
  assert(clock.update(true, 50, durations, 2));
  assert(clock.index() == 1);
  assert(gifFrameCount > 0);
}
