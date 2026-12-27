// Independent virtual shuffle. Same Fisher–Yates as Python. String items only.

#if defined(__APPLE__)
#include <CommonCrypto/CommonDigest.h>
#else
#include <openssl/sha.h>
#endif

#include <cstdint>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::string json_escape(const std::string& s) {
  std::ostringstream o;
  o << '"';
  for (char c : s) {
    if (c == '"' || c == '\\') {
      o << '\\';
    }
    o << c;
  }
  o << '"';
  return o.str();
}

void sha256_raw(const std::string& bytes, unsigned char* digest) {
#if defined(__APPLE__)
  CC_SHA256(reinterpret_cast<const unsigned char*>(bytes.data()),
            static_cast<CC_LONG>(bytes.size()), digest);
#else
  SHA256(reinterpret_cast<const unsigned char*>(bytes.data()), bytes.size(),
         digest);
#endif
}

constexpr int kSha256Len =
#if defined(__APPLE__)
    CC_SHA256_DIGEST_LENGTH;
#else
    SHA256_DIGEST_LENGTH;
#endif

std::string sha256_hex(const std::string& bytes) {
  unsigned char digest[kSha256Len];
  sha256_raw(bytes, digest);
  std::ostringstream out;
  out << std::hex << std::setfill('0');
  for (int i = 0; i < kSha256Len; ++i) {
    out << std::setw(2) << static_cast<int>(digest[i]);
  }
  return out.str();
}

std::vector<unsigned char> sha256_bytes(const std::string& bytes) {
  unsigned char digest[kSha256Len];
  sha256_raw(bytes, digest);
  return std::vector<unsigned char>(digest, digest + kSha256Len);
}

uint64_t be64(const std::vector<unsigned char>& d) {
  uint64_t v = 0;
  for (int i = 0; i < 8; ++i) {
    v = (v << 8) | d[static_cast<size_t>(i)];
  }
  return v;
}

std::string extract(const std::string& s, const std::string& key) {
  std::string needle = "\"" + key + "\"";
  auto p = s.find(needle);
  if (p == std::string::npos) {
    throw std::runtime_error("missing " + key);
  }
  p = s.find(':', p);
  auto q = s.find('"', p + 1);
  auto r = s.find('"', q + 1);
  return s.substr(q + 1, r - q - 1);
}

std::vector<std::string> extract_items(const std::string& s) {
  auto p = s.find("\"items\"");
  if (p == std::string::npos) {
    throw std::runtime_error("missing items");
  }
  p = s.find('[', p);
  auto e = s.find(']', p);
  std::string body = s.substr(p + 1, e - p - 1);
  std::vector<std::string> out;
  size_t i = 0;
  while (i < body.size()) {
    while (i < body.size() && (body[i] == ' ' || body[i] == ',' || body[i] == '\n')) {
      ++i;
    }
    if (i >= body.size() || body[i] != '"') {
      break;
    }
    ++i;
    std::string cur;
    while (i < body.size() && body[i] != '"') {
      cur.push_back(body[i++]);
    }
    out.push_back(cur);
    if (i < body.size()) {
      ++i;
    }
  }
  return out;
}

}  // namespace

int main() {
  std::string raw((std::istreambuf_iterator<char>(std::cin)),
                  std::istreambuf_iterator<char>());
  try {
    std::string seed = extract(raw, "seed");
    std::string counter_id = extract(raw, "counter_id");
    std::string image_set_id = extract(raw, "image_set_id");
    std::string shuffled_at = extract(raw, "shuffled_at");
    auto items = extract_items(raw);
    for (int i = static_cast<int>(items.size()) - 1; i > 0; --i) {
      std::ostringstream msg;
      msg << "zte-count:" << seed << ":" << i;
      auto digest = sha256_bytes(msg.str());
      size_t j = static_cast<size_t>(be64(digest) % static_cast<uint64_t>(i + 1));
      std::swap(items[static_cast<size_t>(i)], items[j]);
    }
    std::ostringstream arr;
    arr << '[';
    for (size_t i = 0; i < items.size(); ++i) {
      if (i) {
        arr << ',';
      }
      arr << json_escape(items[i]);
    }
    arr << ']';
    std::string hash = sha256_hex(arr.str());
    std::cout << "{\"record\":{\"@type\":\"ZTE.VirtualShuffle\","
              << "\"image_set_id\":" << json_escape(image_set_id) << ","
              << "\"counter_id\":" << json_escape(counter_id) << ","
              << "\"seed\":" << json_escape(seed) << ","
              << "\"order\":" << arr.str() << ","
              << "\"order_sha256\":" << json_escape(hash) << ","
              << "\"shuffled_at\":" << json_escape(shuffled_at) << "},"
              << "\"items\":" << arr.str() << "}\n";
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
  return 0;
}
