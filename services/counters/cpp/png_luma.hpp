#pragma once

#include <cstdint>
#include <string>
#include <vector>

// 8-bit grayscale PNG (color type 0). Occupancy fixtures are PIL mode L.
struct LumaImage {
  int width = 0;
  int height = 0;
  std::vector<std::uint8_t> px;
};

LumaImage load_luma_png(const std::string& path);
std::uint8_t luma_at(const LumaImage& im, int x, int y);
