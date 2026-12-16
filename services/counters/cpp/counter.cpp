// First C++ CounterDriver slice: occupancy PNG → ZTE.WireBallot.
// Mark classification lives here. Do not share it with Python/Go/Rust.
// Shared LCD later may hash files and copy rectangles only.

#include "png_luma.hpp"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct Region {
  std::string option_id;
  std::string contest_id;
  int x = 0;
  int y = 0;
  int width = 0;
  int height = 0;
};

struct Fill {
  std::string option_id;
  std::string contest_id;
  double frac = 0;
};

std::string json_escape(const std::string& s) {
  std::string o;
  o.reserve(s.size());
  for (char c : s) {
    if (c == '"' || c == '\\') {
      o.push_back('\\');
    }
    o.push_back(c);
  }
  return o;
}

std::string extract_string_opt(const std::string& obj, const char* key) {
  const std::string needle = std::string("\"") + key + "\"";
  auto k = obj.find(needle);
  if (k == std::string::npos) {
    return "";
  }
  auto colon = obj.find(':', k + needle.size());
  auto q1 = obj.find('"', colon);
  auto q2 = obj.find('"', q1 + 1);
  if (q1 == std::string::npos || q2 == std::string::npos) {
    return "";
  }
  return obj.substr(q1 + 1, q2 - q1 - 1);
}

std::string extract_string(const std::string& obj, const char* key) {
  const std::string needle = std::string("\"") + key + "\"";
  auto k = obj.find(needle);
  if (k == std::string::npos) {
    throw std::runtime_error(std::string("missing ") + key);
  }
  auto colon = obj.find(':', k + needle.size());
  auto q1 = obj.find('"', colon);
  auto q2 = obj.find('"', q1 + 1);
  if (q1 == std::string::npos || q2 == std::string::npos) {
    throw std::runtime_error(std::string("bad string ") + key);
  }
  return obj.substr(q1 + 1, q2 - q1 - 1);
}

int extract_int(const std::string& obj, const char* key) {
  const std::string needle = std::string("\"") + key + "\"";
  auto k = obj.find(needle);
  if (k == std::string::npos) {
    throw std::runtime_error(std::string("missing ") + key);
  }
  auto colon = obj.find(':', k + needle.size());
  std::size_t i = colon + 1;
  while (i < obj.size() && std::isspace(static_cast<unsigned char>(obj[i]))) {
    ++i;
  }
  return std::stoi(obj.substr(i));
}

std::vector<Region> load_regions(const std::string& path) {
  std::ifstream in(path);
  if (!in) {
    throw std::runtime_error("cannot open geometry JSON");
  }
  std::ostringstream ss;
  ss << in.rdbuf();
  const std::string text = ss.str();
  std::vector<Region> out;
  std::size_t pos = 0;
  while (true) {
    auto a = text.find('{', pos);
    if (a == std::string::npos) {
      break;
    }
    auto b = text.find('}', a);
    if (b == std::string::npos) {
      break;
    }
    const std::string obj = text.substr(a, b - a + 1);
    pos = b + 1;
    if (obj.find("\"option_id\"") == std::string::npos) {
      continue;
    }
    Region r;
    r.option_id = extract_string(obj, "option_id");
    r.contest_id = extract_string_opt(obj, "contest_id");
    r.x = extract_int(obj, "x");
    r.y = extract_int(obj, "y");
    r.width = extract_int(obj, "width");
    r.height = extract_int(obj, "height");
    out.push_back(std::move(r));
  }
  if (out.empty()) {
    throw std::runtime_error("no selection regions");
  }
  return out;
}

std::map<std::string, int> load_vote_for(const std::string& path) {
  std::ifstream in(path);
  std::ostringstream ss;
  ss << in.rdbuf();
  const std::string text = ss.str();
  std::map<std::string, int> out;
  auto k = text.find("\"vote_for\"");
  if (k == std::string::npos) {
    return out;
  }
  auto brace = text.find('{', k);
  auto end = text.find('}', brace);
  if (brace == std::string::npos || end == std::string::npos) {
    return out;
  }
  const std::string body = text.substr(brace, end - brace + 1);
  std::size_t pos = 0;
  while (true) {
    auto q1 = body.find('"', pos);
    if (q1 == std::string::npos) {
      break;
    }
    auto q2 = body.find('"', q1 + 1);
    if (q2 == std::string::npos) {
      break;
    }
    const std::string key = body.substr(q1 + 1, q2 - q1 - 1);
    if (key == "vote_for") {
      pos = q2 + 1;
      continue;
    }
    auto colon = body.find(':', q2);
    if (colon == std::string::npos || colon > end - brace) {
      break;
    }
    out[key] = std::stoi(body.substr(colon + 1));
    pos = colon + 1;
  }
  return out;
}

// Vote-for-1: most filled above threshold; tie epsilon is half the knob.
// Vote-for-N and missing vote_for: occupancy bits. Not Python interpret_contest.
std::map<std::string, std::string> contest_states(
    const std::vector<Fill>& fills,
    const std::map<std::string, int>& vote_for,
    double threshold
) {
  std::map<std::string, std::string> states;
  std::map<std::string, std::vector<const Fill*>> groups;
  for (const auto& f : fills) {
    states[f.option_id] = "no_mark";
    groups[f.contest_id].push_back(&f);
  }
  const double eps = 0.5 * threshold;
  for (auto& [cid, rows] : groups) {
    auto it = vote_for.find(cid);
    const bool occupancy = it == vote_for.end();
    const int vf = occupancy ? 0 : it->second;
    std::vector<const Fill*> above;
    for (const Fill* f : rows) {
      if (f->frac >= threshold) {
        above.push_back(f);
      }
    }
    if (occupancy || vf != 1) {
      for (const Fill* f : above) {
        states[f->option_id] = "mark";
      }
      continue;
    }
    if (above.empty()) {
      continue;
    }
    double top = above[0]->frac;
    for (const Fill* f : above) {
      if (f->frac > top) {
        top = f->frac;
      }
    }
    std::vector<const Fill*> tied;
    for (const Fill* f : above) {
      if ((top - f->frac) < eps) {
        tied.push_back(f);
      }
    }
    if (tied.size() > 1) {
      for (const Fill* f : tied) {
        states[f->option_id] = "mark";
      }
    } else {
      states[tied[0]->option_id] = "mark";
    }
  }
  return states;
}

// Independent of capture/wire_read.py: inner-half ellipse, luma < 128,
// no empty-style subtract, no 6 px mask inset.
double inner_fill(const LumaImage& im, const Region& r) {
  const double cx = r.x + r.width / 2.0;
  const double cy = r.y + r.height / 2.0;
  const double rx = r.width / 2.0;
  const double ry = r.height / 2.0;
  if (rx < 1.0 || ry < 1.0) {
    return 0.0;
  }
  int samples = 0;
  int dark = 0;
  const int x0 = std::max(0, r.x);
  const int y0 = std::max(0, r.y);
  const int x1 = std::min(im.width, r.x + r.width);
  const int y1 = std::min(im.height, r.y + r.height);
  for (int y = y0; y < y1; ++y) {
    for (int x = x0; x < x1; ++x) {
      const double nx = (x + 0.5 - cx) / rx;
      const double ny = (y + 0.5 - cy) / ry;
      // Radius 0.5 of the published oval: outline of an empty bubble stays out.
      if (nx * nx + ny * ny > 0.25) {
        continue;
      }
      ++samples;
      if (luma_at(im, x, y) < 128) {
        ++dark;
      }
    }
  }
  if (samples == 0) {
    return 0.0;
  }
  return static_cast<double>(dark) / static_cast<double>(samples);
}

void usage() {
  std::cerr << "usage: zte-counter-cpp --png FILE --geometry FILE "
               "--ballot-id ID [--threshold 0.10]\n";
}

}  // namespace

int main(int argc, char** argv) {
  std::string png_path;
  std::string geo_path;
  std::string ballot_id;
  double threshold = 0.10;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    auto need = [&](const char* name) -> std::string {
      if (i + 1 >= argc) {
        throw std::runtime_error(std::string("missing value for ") + name);
      }
      return argv[++i];
    };
    if (a == "--png") {
      png_path = need("--png");
    } else if (a == "--geometry") {
      geo_path = need("--geometry");
    } else if (a == "--ballot-id") {
      ballot_id = need("--ballot-id");
    } else if (a == "--threshold") {
      threshold = std::stod(need("--threshold"));
    } else if (a == "--help") {
      usage();
      return 0;
    } else {
      std::cerr << "unknown arg " << a << "\n";
      usage();
      return 2;
    }
  }
  if (png_path.empty() || geo_path.empty() || ballot_id.empty()) {
    usage();
    return 2;
  }
  try {
    const LumaImage im = load_luma_png(png_path);
    auto regions = load_regions(geo_path);
    const auto vote_for = load_vote_for(geo_path);
    std::vector<Fill> fills;
    fills.reserve(regions.size());
    for (const auto& r : regions) {
      fills.push_back({r.option_id, r.contest_id, inner_fill(im, r)});
    }
    const auto states = contest_states(fills, vote_for, threshold);
    struct Mark {
      std::string option_id;
      std::string state;
    };
    std::vector<Mark> marks;
    marks.reserve(fills.size());
    for (const auto& f : fills) {
      auto it = states.find(f.option_id);
      marks.push_back({f.option_id, it == states.end() ? "no_mark" : it->second});
    }
    std::sort(marks.begin(), marks.end(),
              [](const Mark& a, const Mark& b) { return a.option_id < b.option_id; });
    std::cout << "{\n  \"@type\": \"ZTE.WireBallot\",\n  \"ballot_id\": \""
              << json_escape(ballot_id) << "\",\n  \"marks\": [\n";
    for (std::size_t i = 0; i < marks.size(); ++i) {
      std::cout << "    {\"option_id\": \"" << json_escape(marks[i].option_id)
                << "\", \"state\": \"" << marks[i].state << "\"}";
      if (i + 1 < marks.size()) {
        std::cout << ",";
      }
      std::cout << "\n";
    }
    std::cout << "  ]\n}\n";
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
  return 0;
}
