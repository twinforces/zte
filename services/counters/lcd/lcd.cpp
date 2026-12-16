// Shared C++ LCD: SHA-256 of stored file bytes.
// No mark classification. Counters must not call this to decide mark/no-mark.

#include <CommonCrypto/CommonDigest.h>

#include <cstdint>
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
  unsigned char digest[CC_SHA256_DIGEST_LENGTH];
  CC_SHA256(bytes.data(), static_cast<CC_LONG>(bytes.size()), digest);
  std::ostringstream out;
  out << std::hex << std::setfill('0');
  for (int i = 0; i < CC_SHA256_DIGEST_LENGTH; ++i) {
    out << std::setw(2) << static_cast<int>(digest[i]);
  }
  return out.str();
}

}  // namespace

int main(int argc, char** argv) {
  if (argc != 3 || std::string(argv[1]) != "--sha256") {
    std::cerr << "usage: zte-lcd --sha256 PATH\n";
    return 2;
  }
  try {
    auto bytes = read_all(argv[2]);
    std::cout << sha256_hex(bytes) << "\n";
    return 0;
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
}
