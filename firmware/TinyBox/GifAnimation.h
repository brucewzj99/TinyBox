#pragma once
#include <stddef.h>
#include <stdint.h>
#include "GifClock.h"

#if defined(__has_include)
#  if __has_include("GifFrames.h")
#    include "GifFrames.h"
#    define TINYBOX_CUSTOM_GIF 1
#  endif
#endif

#ifndef TINYBOX_CUSTOM_GIF
// Small original demo animation; custom GIF frames replace it at build time.
static const uint16_t gifDurations[] = {120, 120, 120, 120, 120, 120, 120, 120};
#endif

static const size_t gifFrameCount = sizeof(gifDurations) / sizeof(gifDurations[0]);
static_assert(gifFrameCount > 0 && gifFrameCount <= 16, "GIF frame budget exceeded");
#ifdef TINYBOX_CUSTOM_GIF
static_assert(sizeof(gifFrames[0]) == 96 * 64, "GIF dimensions must be 96x64 RGB332");
static_assert(sizeof(gifFrames) / sizeof(gifFrames[0]) == gifFrameCount, "GIF timing mismatch");
#endif
