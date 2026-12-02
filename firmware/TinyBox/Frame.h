#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct Frame {
  char header[19] = "TINYBOX";
  char title[19] = "";
  char subtitle[19] = "";
  char detail[19] = "";
  uint8_t progress = 0;
  bool playing = false;
};

class FrameReceiver {
 public:
  void reset() { nextField = 0; }

  bool receive(const uint8_t *packet, size_t length, uint32_t now, Frame &frame) {
    if (length < 2 || length > 20 || packet[1] != ':') {
      reset();
      return false;
    }

    if (packet[0] == 'H') {
      reset();
      startedAt = now;
    }
    const char fields[] = "HTUAP";
    if (packet[0] != fields[nextField] || now - startedAt > 1200) {
      reset();
      return false;
    }

    const uint8_t *value = packet + 2;
    const size_t size = length - 2;
    if (nextField == 4) {
      reset();
      if (size != 4 || (value[0] != '0' && value[0] != '1')) return false;
      unsigned int progress = 0;
      for (size_t i = 1; i < size; ++i) {
        if (value[i] < '0' || value[i] > '9') return false;
        progress = progress * 10 + value[i] - '0';
      }
      if (progress > 100) return false;
      pending.playing = value[0] == '1';
      pending.progress = progress;
      frame = pending;
      return true;
    }

    char *const text[] = {pending.header, pending.title, pending.subtitle, pending.detail};
    memcpy(text[nextField], value, size);
    text[nextField][size] = '\0';
    ++nextField;
    return false;
  }

 private:
  Frame pending;
  uint32_t startedAt = 0;
  uint8_t nextField = 0;
};
