#pragma once
#include <stdint.h>
#include <stddef.h>

// Three-by-five uppercase glyphs, row-major, with one-pixel spacing.
inline uint16_t compactGlyph(char c) {
  if (c >= 'a' && c <= 'z') c -= 'a' - 'A';
  switch (c) {
    case '0': return 0x7b6f;
    case '1': return 0x2c97;
    case '2': return 0x62a7;
    case '3': return 0x628e;
    case '4': return 0x5bc9;
    case '5': return 0x798e;
    case '6': return 0x39aa;
    case '7': return 0x7292;
    case '8': return 0x2aaa;
    case '9': return 0x2ace;
    case 'A': return 0x2bed;
    case 'B': return 0x6bae;
    case 'C': return 0x3923;
    case 'D': return 0x6b6e;
    case 'E': return 0x79a7;
    case 'F': return 0x79a4;
    case 'G': return 0x396b;
    case 'H': return 0x5bed;
    case 'I': return 0x7497;
    case 'J': return 0x126a;
    case 'K': return 0x5bad;
    case 'L': return 0x4927;
    case 'M': return 0x5fed;
    case 'N': return 0x5ffd;
    case 'O': return 0x2b6a;
    case 'P': return 0x6ba4;
    case 'Q': return 0x2b7b;
    case 'R': return 0x6bad;
    case 'S': return 0x388e;
    case 'T': return 0x7492;
    case 'U': return 0x5b6f;
    case 'V': return 0x5b6a;
    case 'W': return 0x5bfd;
    case 'X': return 0x5aad;
    case 'Y': return 0x5a92;
    case 'Z': return 0x72a7;
    case ' ': return 0x0;
    case '.': return 0x2;
    case ',': return 0x14;
    case ':': return 0x410;
    case '-': return 0x1c0;
    case '/': return 0x12a4;
    case '%': return 0x52a5;
    case '+': return 0x5d0;
    case '*': return 0xaa8;
    case '?': return 0x6282;
    case '!': return 0x2482;
    case '_': return 0x7;
    case '\'': return 0x2400;
    case '(': return 0x1491;
    case ')': return 0x4494;
    default: return 0x6282;
  }
}

inline size_t compactChars(size_t width, size_t length) {
  const size_t maxChars = (width + 1) / 4;
  return length < maxChars ? length : maxChars;
}

inline bool compactPixel(char c, uint8_t x, uint8_t y) {
  if (x >= 3 || y >= 5) return false;
  return (compactGlyph(c) & (1u << (14 - y * 3 - x))) != 0;
}
