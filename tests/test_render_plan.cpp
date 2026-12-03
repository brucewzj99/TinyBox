#include <assert.h>
#include <string.h>
#include "../firmware/TinyBox/RenderPlan.h"

int main() {
  Frame oldFrame;
  strcpy(oldFrame.header, "SPOTIFY");
  strcpy(oldFrame.title, "Old song");
  strcpy(oldFrame.subtitle, "Second line");
  strcpy(oldFrame.detail, "Artist");
  oldFrame.playing = true;
  oldFrame.progress = 25;
  Frame next = oldFrame;

  assert(planRender(oldFrame, next, false, true, true, 60, 60).full);
  RenderPlan plan = planRender(oldFrame, next, true, true, true, 60, 60);
  assert(!plan.full && !plan.title && !plan.subtitle && !plan.detail && !plan.progress && !plan.playing && !plan.battery);
  next.progress = 26;
  plan = planRender(oldFrame, next, true, true, true, 60, 60);
  assert(!plan.full && plan.progress && !plan.title && !plan.detail);
  strcpy(next.title, "New");
  next.subtitle[0] = '\0';
  strcpy(next.detail, "Other artist");
  next.playing = false;
  plan = planRender(oldFrame, next, true, true, true, 60, 61);
  assert(!plan.full && plan.title && plan.subtitle && plan.detail && plan.progress && plan.playing && plan.battery);
  assert(planRender(oldFrame, next, true, true, false, 60, 61).full);
  strcpy(next.header, "CLOCK");
  assert(planRender(oldFrame, next, true, true, true, 60, 61).full);

  strcpy(oldFrame.header, "W2F0SPOTIFY");
  next = oldFrame;
  plan = planRender(oldFrame, next, true, true, true, 60, 61);
  assert(!plan.full && !plan.battery);

  strcpy(oldFrame.header, "W2H1SPWE");
  strcpy(oldFrame.title, "Song");
  strcpy(oldFrame.subtitle, "29 C");
  strcpy(oldFrame.detail, "Artist|1H32L25");
  next = oldFrame;
  next.progress++;
  plan = planRender(oldFrame, next, true, true, true, 60, 60);
  assert(!plan.full && plan.progress && !plan.title && !plan.detail && !plan.otherWidget);
  strcpy(next.subtitle, "30 C");
  strcpy(next.detail, "Singer|2H32L25");
  plan = planRender(oldFrame, next, true, true, true, 60, 60);
  assert(!plan.full && plan.detail && plan.otherWidget);

  strcpy(oldFrame.header, "W2V0WESP");
  strcpy(oldFrame.title, "29 C");
  strcpy(oldFrame.subtitle, "Song");
  strcpy(oldFrame.detail, "1H32L25|Artist");
  next = oldFrame;
  strcpy(next.subtitle, "New song");
  strcpy(next.detail, "1H32L25|Singer");
  plan = planRender(oldFrame, next, true, true, true, 60, 61);
  assert(!plan.full && plan.title && plan.detail && !plan.otherWidget && !plan.battery);
  strcpy(next.header, "W2V0SPWE");
  assert(planRender(oldFrame, next, true, true, true, 60, 60).full);
}
