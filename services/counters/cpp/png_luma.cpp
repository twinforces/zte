#include "png_luma.hpp"

#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <zlib.h>

namespace {

constexpr std::uint8_t kSig[8] = {137, 80, 78, 71, 13, 10, 26, 10};

std::uint32_t read_be32(const std::uint8_t* p) {
  return (std::uint32_t(p[0]) << 24) | (std::uint32_t(p[1]) << 16) |
         (std::uint32_t(p[2]) << 8) | std::uint32_t(p[3]);
}

std::uint8_t paeth(int a, int b, int c) {
  const int p = a + b - c;
  const int pa = std::abs(p - a);
  const int pb = std::abs(p - b);
  const int pc = std::abs(p - c);
  if (pa <= pb && pa <= pc) {
    return static_cast<std::uint8_t>(a);
  }
  if (pb <= pc) {
    return static_cast<std::uint8_t>(b);
  }
  return static_cast<std::uint8_t>(c);
}

void unfilter(std::vector<std::uint8_t>& raw, int width, int height) {
  const int stride = width;
  const int row = stride + 1;
  std::vector<std::uint8_t> out(static_cast<std::size_t>(width) * height);
  for (int y = 0; y < height; ++y) {
    const std::uint8_t* in = raw.data() + static_cast<std::size_t>(y) * row;
    const std::uint8_t filter = in[0];
    const std::uint8_t* src = in + 1;
    std::uint8_t* dst = out.data() + static_cast<std::size_t>(y) * stride;
    const std::uint8_t* up =
        y == 0 ? nullptr : out.data() + static_cast<std::size_t>(y - 1) * stride;
    for (int x = 0; x < stride; ++x) {
      const int a = x == 0 ? 0 : dst[x - 1];
      const int b = up ? up[x] : 0;
      const int c = (x == 0 || !up) ? 0 : up[x - 1];
      std::uint8_t v = src[x];
      switch (filter) {
        case 0:
          break;
        case 1:
          v = static_cast<std::uint8_t>(v + a);
          break;
        case 2:
          v = static_cast<std::uint8_t>(v + b);
          break;
        case 3:
          v = static_cast<std::uint8_t>(v + ((a + b) / 2));
          break;
        case 4:
          v = static_cast<std::uint8_t>(v + paeth(a, b, c));
          break;
        default:
          throw std::runtime_error("unsupported PNG filter");
      }
      dst[x] = v;
    }
  }
  raw.swap(out);
}

}  // namespace

LumaImage load_luma_png(const std::string& path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) {
    throw std::runtime_error("cannot open PNG");
  }
  std::vector<std::uint8_t> file((std::istreambuf_iterator<char>(in)),
                                 std::istreambuf_iterator<char>());
  if (file.size() < 8 || std::memcmp(file.data(), kSig, 8) != 0) {
    throw std::runtime_error("not a PNG");
  }
  std::uint32_t width = 0;
  std::uint32_t height = 0;
  int bit_depth = 0;
  int color_type = -1;
  std::vector<std::uint8_t> idat;
  std::size_t i = 8;
  while (i + 12 <= file.size()) {
    const std::uint32_t len = read_be32(file.data() + i);
    if (i + 12 + len > file.size()) {
      throw std::runtime_error("truncated PNG chunk");
    }
    const char* type = reinterpret_cast<const char*>(file.data() + i + 4);
    const std::uint8_t* data = file.data() + i + 8;
    if (std::memcmp(type, "IHDR", 4) == 0) {
      if (len < 13) {
        throw std::runtime_error("bad IHDR");
      }
      width = read_be32(data);
      height = read_be32(data + 4);
      bit_depth = data[8];
      color_type = data[9];
      if (data[10] != 0 || data[11] != 0 || data[12] != 0) {
        throw std::runtime_error("PNG must be non-interlaced deflate");
      }
    } else if (std::memcmp(type, "IDAT", 4) == 0) {
      idat.insert(idat.end(), data, data + len);
    } else if (std::memcmp(type, "IEND", 4) == 0) {
      break;
    }
    i += 12 + len;
  }
  if (bit_depth != 8 || color_type != 0 || width == 0 || height == 0) {
    throw std::runtime_error("PNG must be 8-bit grayscale");
  }
  uLongf dest_len =
      static_cast<uLongf>(height) * (static_cast<uLongf>(width) + 1) + 64;
  std::vector<std::uint8_t> raw(dest_len);
  int z = uncompress(raw.data(), &dest_len, idat.data(),
                     static_cast<uLong>(idat.size()));
  if (z != Z_OK) {
    throw std::runtime_error("PNG inflate failed");
  }
  raw.resize(dest_len);
  const std::size_t need =
      static_cast<std::size_t>(height) * (static_cast<std::size_t>(width) + 1);
  if (raw.size() < need) {
    throw std::runtime_error("PNG scanlines short");
  }
  unfilter(raw, static_cast<int>(width), static_cast<int>(height));
  LumaImage im;
  im.width = static_cast<int>(width);
  im.height = static_cast<int>(height);
  im.px = std::move(raw);
  return im;
}

std::uint8_t luma_at(const LumaImage& im, int x, int y) {
  if (x < 0 || y < 0 || x >= im.width || y >= im.height) {
    return 255;
  }
  return im.px[static_cast<std::size_t>(y) * im.width + x];
}
