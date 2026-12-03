#pragma once

#include "Frame.h"
#include "WidgetLayout.h"

// Compare with the last frame actually drawn, not merely the last received one.
struct RenderPlan {
  bool full = false;
  bool title = false;
  bool subtitle = false;
  bool detail = false;
  bool progress = false;
  bool playing = false;
  bool otherWidget = false;
  bool battery = false;
};

inline RenderPlan planRender(const Frame &oldFrame, const Frame &nextFrame,
                             bool valid, bool oldConnected, bool connected,
                             int oldBattery, int battery) {
  RenderPlan plan;
  if (!valid || oldConnected != connected || strcmp(oldFrame.header, nextFrame.header)) {
    plan.full = true;
    return plan;
  }
  WidgetLayout layout;
  const bool split = decodeSplit(nextFrame.header, layout);
  bool showBattery = true;
  const char *header = fullHeader(nextFrame.header, showBattery);
  const bool firstMusic = split && !strcmp(layout.first, "SP");
  const bool secondMusic = split && !strcmp(layout.second, "SP");
  if (!connected || (split ? !firstMusic && !secondMusic : strcmp(header, "SPOTIFY") != 0)) {
    plan.full = true;
    return plan;
  }
  plan.battery = (split ? layout.battery : showBattery) && oldBattery != battery;
  plan.progress = oldFrame.progress != nextFrame.progress;
  plan.playing = oldFrame.playing != nextFrame.playing;
  if (!split) {
    plan.title = strcmp(oldFrame.title, nextFrame.title) != 0;
    plan.subtitle = strcmp(oldFrame.subtitle, nextFrame.subtitle) != 0;
    plan.detail = strcmp(oldFrame.detail, nextFrame.detail) != 0;
    return plan;
  }
  char oldFirst[9], oldSecond[9], nextFirst[9], nextSecond[9];
  splitAux(oldFrame.detail, oldFirst, oldSecond);
  splitAux(nextFrame.detail, nextFirst, nextSecond);
  plan.title = strcmp(firstMusic ? oldFrame.title : oldFrame.subtitle,
                      firstMusic ? nextFrame.title : nextFrame.subtitle) != 0;
  plan.detail = strcmp(firstMusic ? oldFirst : oldSecond, firstMusic ? nextFirst : nextSecond) != 0;
  plan.otherWidget = strcmp(firstMusic ? oldFrame.subtitle : oldFrame.title,
                            firstMusic ? nextFrame.subtitle : nextFrame.title) != 0 ||
                     strcmp(firstMusic ? oldSecond : oldFirst, firstMusic ? nextSecond : nextFirst) != 0;
  return plan;
}
