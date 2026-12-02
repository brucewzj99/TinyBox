#pragma once
#include <stddef.h>
#include <stdint.h>

// Advance at most one frame per loop; never block BLE or button handling.
class GifClock {
 public:
  bool update(bool enabled, uint32_t now, const uint16_t *durations, size_t count) {
    if (!enabled || count == 0) {
      active = false;
      return false;
    }
    if (!active) {
      active = true;
      current = 0;
      started = now;
      return true;
    }
    if (now - started >= durations[current]) {
      current = (current + 1) % count;
      started = now;
      return true;
    }
    return false;
  }
  size_t index() const { return current; }

 private:
  bool active = false;
  size_t current = 0;
  uint32_t started = 0;
};
