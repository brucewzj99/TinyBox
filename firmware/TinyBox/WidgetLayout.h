#pragma once
#include <stdint.h>
#include <string.h>
#include <stddef.h>

struct WidgetLayout {
  char mode = 'F';
  bool battery = true;
  char first[3] = "";
  char second[3] = "";
};

inline bool widgetCode(const char *code) {
  const char *const supported[] = {"CL", "WE", "SP", "HO", "CP", "RA", "CX", "CA", "AG", "ST", "RN"};
  for (const char *name : supported) if (strcmp(code, name) == 0) return true;
  return false;
}

inline bool decodeSplit(const char *header, WidgetLayout &out) {
  if (strlen(header) != 8 || header[0] != 'W' || header[1] != '2' ||
      (header[2] != 'H' && header[2] != 'V') || (header[3] != '0' && header[3] != '1')) return false;
  WidgetLayout candidate;
  candidate.mode = header[2];
  candidate.battery = header[3] == '1';
  memcpy(candidate.first, header + 4, 2);
  memcpy(candidate.second, header + 6, 2);
  if (!widgetCode(candidate.first) || !widgetCode(candidate.second) ||
      (strcmp(candidate.first, "SP") == 0 && strcmp(candidate.second, "SP") == 0)) return false;
  out = candidate;
  return true;
}

inline const char *fullHeader(const char *header, bool &battery) {
  battery = strncmp(header, "W2F0", 4) != 0;
  return battery ? header : header + 4;
}

inline void splitAux(const char *input, char *first, char *second) {
  first[0] = second[0] = '\0';
  const char *separator = strchr(input, '|');
  if (!separator) return;
  size_t length = static_cast<size_t>(separator - input);
  if (length > 8) length = 8;
  memcpy(first, input, length);
  first[length] = '\0';
  strncpy(second, separator + 1, 8);
  second[8] = '\0';
}

inline uint8_t weatherIcon(unsigned int code) {
  if (code == 0) return 1;
  if (code == 1 || code == 2) return 2;
  if (code == 3 || code == 45 || code == 48) return 3;
  if (code == 71 || code == 73 || code == 75 || code == 77 || code == 85 || code == 86) return 5;
  if (code >= 51 && code <= 82) return 4;
  if (code >= 95 && code <= 99) return 6;
  return 0;
}

inline int percentIn(const char *text) {
  const char *end = strchr(text, '%');
  if (!end || end == text) return -1;
  const char *start = end;
  while (start > text && start[-1] >= '0' && start[-1] <= '9') --start;
  if (start == end || end - start > 3) return -1;
  int value = 0;
  while (start < end) value = value * 10 + *start++ - '0';
  return value <= 100 ? value : -1;
}
