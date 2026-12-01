#include <assert.h>
#include "../firmware/TinyBox/Frame.h"

bool receive(FrameReceiver &receiver, Frame &frame, const char *message, uint32_t now = 0) {
  return receiver.receive(reinterpret_cast<const uint8_t *>(message), strlen(message), now, frame);
}

int main() {
  Frame frame;
  FrameReceiver receiver;
  assert(!receive(receiver, frame, "H:CLOCK"));
  assert(!receive(receiver, frame, "T:10:30:00"));
  assert(!receive(receiver, frame, "U:Tue 01 Dec"));
  assert(!receive(receiver, frame, "A:Local time"));
  assert(receive(receiver, frame, "P:0000"));
  assert(strcmp(frame.header, "CLOCK") == 0);
  assert(strcmp(frame.subtitle, "Tue 01 Dec") == 0);

  assert(!receive(receiver, frame, "H:SPOTIFY"));
  assert(!receive(receiver, frame, "T:Song"));
  // A dropped subtitle must not publish a partial frame.
  assert(!receive(receiver, frame, "A:Artist"));
  assert(!receive(receiver, frame, "P:1050"));
  assert(strcmp(frame.header, "CLOCK") == 0);

  assert(!receive(receiver, frame, "H:SPOTIFY"));
  assert(!receive(receiver, frame, "T:Song", 150));
  assert(!receive(receiver, frame, "U:", 300));
  assert(!receive(receiver, frame, "A:Artist", 450));
  assert(!receive(receiver, frame, "P:1050", 1201));
  assert(strcmp(frame.header, "CLOCK") == 0);

  assert(!receive(receiver, frame, "H:SPOTIFY"));
  assert(!receive(receiver, frame, "T:Song"));
  receiver.reset();
  assert(!receive(receiver, frame, "U:"));
  assert(!receive(receiver, frame, "A:Artist"));
  assert(!receive(receiver, frame, "P:1050"));
  assert(strcmp(frame.header, "CLOCK") == 0);

  assert(!receive(receiver, frame, "H:SPOTIFY"));
  assert(!receive(receiver, frame, "T:Song"));
  assert(!receive(receiver, frame, "U:"));
  assert(!receive(receiver, frame, "A:Artist"));
  assert(!receive(receiver, frame, "P:1101"));
  assert(strcmp(frame.header, "CLOCK") == 0);

  assert(!receive(receiver, frame, "H:HOST"));
  assert(!receive(receiver, frame, "H:SPOTIFY"));
  assert(!receive(receiver, frame, "T:Song"));
  assert(!receive(receiver, frame, "U:"));
  assert(!receive(receiver, frame, "A:Artist"));
  assert(receive(receiver, frame, "P:1050"));
  assert(strcmp(frame.header, "SPOTIFY") == 0);
  assert(strcmp(frame.subtitle, "") == 0);
  assert(frame.playing && frame.progress == 50);
}
