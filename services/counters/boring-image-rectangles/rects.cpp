// Boring Image Rectangles: SHA-256 of stored file bytes, and copy of a
// packed grayscale rectangle. No mark classification. No JPEG decode.
// Counters must not call this to decide mark/no-mark or to rasterize a camera.

#if defined(__APPLE__)
#include <CommonCrypto/CommonDigest.h>
#else
#include <openssl/sha.h>
#endif

#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::vector<std::uint8_t> read_all(const std::string& path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) {
    throw std::runtime_error("cannot read " + path);
  }
  return std::vector<std::uint8_t>((std::istreambuf_iterator<char>(in)),
                                   std::istreambuf_iterator<char>());
}

std::string sha256_hex(const std::vector<std::uint8_t>& bytes) {
#if defined(__APPLE__)
  unsigned char digest[CC_SHA256_DIGEST_LENGTH];
  CC_SHA256(bytes.data(), static_cast<CC_LONG>(bytes.size()), digest);
  const int n = CC_SHA256_DIGEST_LENGTH;
#else
  unsigned char digest[SHA256_DIGEST_LENGTH];
  SHA256(bytes.data(), bytes.size(), digest);
  const int n = SHA256_DIGEST_LENGTH;
#endif
  std::ostringstream out;
  out << std::hex << std::setfill('0');
  for (int i = 0; i < n; ++i) {
    out << std::setw(2) << static_cast<int>(digest[i]);
  }
  return out.str();
}

int require_int(const char* s, const char* name) {
  char* end = nullptr;
  long v = std::strtol(s, &end, 10);
  if (end == s || *end != '\0' || v < 0 || v > 100000) {
    throw std::runtime_error(std::string("bad ") + name);
  }
  return static_cast<int>(v);
}

void copy_rect(const std::vector<std::uint8_t>& bytes, int width, int x, int y,
               int w, int h) {
  if (width <= 0 || w <= 0 || h <= 0) {
    throw std::runtime_error("width, w, and h must be positive");
  }
  if (bytes.size() % static_cast<std::size_t>(width) != 0) {
    throw std::runtime_error("file length is not width times rows");
  }
  int height = static_cast<int>(bytes.size() / static_cast<std::size_t>(width));
  if (x < 0 || y < 0 || x + w > width || y + h > height) {
    throw std::runtime_error("rectangle is outside the raster");
  }
  std::cout << "P5\n" << w << " " << h << "\n255\n";
  for (int row = 0; row < h; ++row) {
    const char* src = reinterpret_cast<const char*>(
        bytes.data() + static_cast<std::size_t>(y + row) * static_cast<std::size_t>(width) +
        static_cast<std::size_t>(x));
    std::cout.write(src, w);
  }
}

}  // namespace

int main(int argc, char** argv) {
  try {
    if (argc == 3 && std::string(argv[1]) == "--sha256") {
      auto bytes = read_all(argv[2]);
      std::cout << sha256_hex(bytes) << "\n";
      return 0;
    }
    if (argc == 8 && std::string(argv[1]) == "--copy-rect") {
      auto bytes = read_all(argv[2]);
      int width = require_int(argv[3], "WIDTH");
      int x = require_int(argv[4], "X");
      int y = require_int(argv[5], "Y");
      int w = require_int(argv[6], "W");
      int h = require_int(argv[7], "H");
      copy_rect(bytes, width, x, y, w, h);
      return 0;
    }
    std::cerr << "usage: zte-boring-rects --sha256 PATH\n"
              << "       zte-boring-rects --copy-rect PATH WIDTH X Y W H\n";
    return 2;
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
}
