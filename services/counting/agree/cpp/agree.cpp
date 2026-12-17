// Independent occupancy agreement. Does not classify marks. Does not average.
// Tiny JSON reader for this document only.

#include <algorithm>
#include <cctype>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

struct Mark {
  std::string option_id;
  std::string state;
};

struct Wire {
  std::string ballot_id;
  std::vector<Mark> marks;
};

struct Report {
  std::string counter_id;
  std::vector<Wire> wires;
};

struct Input {
  std::string image_set_id;
  std::string decided_at;
  std::vector<Report> reports;
};

class Reader {
 public:
  explicit Reader(std::string s) : s_(std::move(s)), i_(0) {}

  void skip() {
    while (i_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[i_]))) {
      ++i_;
    }
  }

  char peek() {
    skip();
    if (i_ >= s_.size()) {
      throw std::runtime_error("unexpected end");
    }
    return s_[i_];
  }

  char get() {
    skip();
    if (i_ >= s_.size()) {
      throw std::runtime_error("unexpected end");
    }
    return s_[i_++];
  }

  void eat(char c) {
    if (get() != c) {
      throw std::runtime_error(std::string("expected ") + c);
    }
  }

  std::string parse_string() {
    eat('"');
    std::string out;
    while (i_ < s_.size()) {
      char c = s_[i_++];
      if (c == '"') {
        return out;
      }
      if (c == '\\' && i_ < s_.size()) {
        out.push_back(s_[i_++]);
      } else {
        out.push_back(c);
      }
    }
    throw std::runtime_error("unterminated string");
  }

  void parse_null() {
    skip();
    if (s_.compare(i_, 4, "null") != 0) {
      throw std::runtime_error("expected null");
    }
    i_ += 4;
  }

  void skip_value();

  std::map<std::string, std::string> parse_mark() {
    eat('{');
    Mark m;
    bool first = true;
    while (peek() != '}') {
      if (!first) {
        eat(',');
      }
      first = false;
      std::string k = parse_string();
      eat(':');
      if (k == "option_id") {
        m.option_id = parse_string();
      } else if (k == "state") {
        m.state = parse_string();
      } else {
        skip_value();
      }
    }
    eat('}');
    std::map<std::string, std::string> row;
    row["option_id"] = m.option_id;
    row["state"] = m.state;
    stash_mark_ = m;
    return row;
  }

  Mark last_mark() const { return stash_mark_; }

  Wire parse_wire() {
    eat('{');
    Wire w;
    bool first = true;
    while (peek() != '}') {
      if (!first) {
        eat(',');
      }
      first = false;
      std::string k = parse_string();
      eat(':');
      if (k == "ballot_id") {
        w.ballot_id = parse_string();
      } else if (k == "marks") {
        eat('[');
        bool mf = true;
        while (peek() != ']') {
          if (!mf) {
            eat(',');
          }
          mf = false;
          parse_mark();
          w.marks.push_back(stash_mark_);
        }
        eat(']');
      } else {
        skip_value();
      }
    }
    eat('}');
    return w;
  }

  Report parse_report() {
    eat('{');
    Report r;
    bool first = true;
    while (peek() != '}') {
      if (!first) {
        eat(',');
      }
      first = false;
      std::string k = parse_string();
      eat(':');
      if (k == "counter_id") {
        r.counter_id = parse_string();
      } else if (k == "wires") {
        eat('[');
        bool wf = true;
        while (peek() != ']') {
          if (!wf) {
            eat(',');
          }
          wf = false;
          r.wires.push_back(parse_wire());
        }
        eat(']');
      } else {
        skip_value();
      }
    }
    eat('}');
    return r;
  }

  Input parse() {
    eat('{');
    Input in;
    bool first = true;
    while (peek() != '}') {
      if (!first) {
        eat(',');
      }
      first = false;
      std::string k = parse_string();
      eat(':');
      if (k == "image_set_id") {
        in.image_set_id = parse_string();
      } else if (k == "decided_at") {
        in.decided_at = parse_string();
      } else if (k == "reports") {
        eat('[');
        bool rf = true;
        while (peek() != ']') {
          if (!rf) {
            eat(',');
          }
          rf = false;
          in.reports.push_back(parse_report());
        }
        eat(']');
      } else {
        skip_value();
      }
    }
    eat('}');
    return in;
  }

 private:
  std::string s_;
  size_t i_;
  Mark stash_mark_{};
};

void Reader::skip_value() {
  char c = peek();
  if (c == '"') {
    parse_string();
    return;
  }
  if (c == '{') {
    eat('{');
    bool first = true;
    while (peek() != '}') {
      if (!first) {
        eat(',');
      }
      first = false;
      parse_string();
      eat(':');
      skip_value();
    }
    eat('}');
    return;
  }
  if (c == '[') {
    eat('[');
    bool first = true;
    while (peek() != ']') {
      if (!first) {
        eat(',');
      }
      first = false;
      skip_value();
    }
    eat(']');
    return;
  }
  if (s_.compare(i_, 4, "true") == 0) {
    i_ += 4;
    return;
  }
  if (s_.compare(i_, 5, "false") == 0) {
    i_ += 5;
    return;
  }
  if (s_.compare(i_, 4, "null") == 0) {
    i_ += 4;
    return;
  }
  while (i_ < s_.size() &&
         (std::isdigit(static_cast<unsigned char>(s_[i_])) || s_[i_] == '-' ||
          s_[i_] == '.' || s_[i_] == 'e' || s_[i_] == 'E' || s_[i_] == '+')) {
    ++i_;
  }
}

std::string fingerprint(const std::vector<Wire>& wires) {
  std::vector<std::pair<std::string, std::string>> rows;
  for (const auto& w : wires) {
    std::vector<Mark> ms = w.marks;
    std::sort(ms.begin(), ms.end(), [](const Mark& a, const Mark& b) {
      if (a.option_id != b.option_id) {
        return a.option_id < b.option_id;
      }
      return a.state < b.state;
    });
    std::ostringstream marks;
    for (size_t i = 0; i < ms.size(); ++i) {
      if (i) {
        marks << ",";
      }
      marks << ms[i].option_id << "=" << ms[i].state;
    }
    rows.push_back({w.ballot_id, marks.str()});
  }
  std::sort(rows.begin(), rows.end());
  std::ostringstream out;
  for (size_t i = 0; i < rows.size(); ++i) {
    if (i) {
      out << "|";
    }
    out << rows[i].first << ":" << rows[i].second;
  }
  return out.str();
}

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

std::string json_ids(const std::vector<std::string>& ids) {
  std::ostringstream o;
  o << '[';
  for (size_t i = 0; i < ids.size(); ++i) {
    if (i) {
      o << ',';
    }
    o << json_escape(ids[i]);
  }
  o << ']';
  return o.str();
}

}  // namespace

int main() {
  std::string raw((std::istreambuf_iterator<char>(std::cin)),
                  std::istreambuf_iterator<char>());
  try {
    Reader r(raw);
    Input in = r.parse();
    if (in.reports.size() != 3) {
      std::cerr << "agreement needs exactly three counters\n";
      return 1;
    }
    std::vector<std::string> ids;
    std::vector<std::string> fps;
    for (const auto& rep : in.reports) {
      if (rep.counter_id.empty() ||
          std::find(ids.begin(), ids.end(), rep.counter_id) != ids.end()) {
        std::cerr << "counter_ids must be distinct\n";
        return 1;
      }
      ids.push_back(rep.counter_id);
      fps.push_back(fingerprint(rep.wires));
    }
    bool agreed = fps[0] == fps[1] && fps[1] == fps[2];
    std::string status = agreed ? "agreed" : "disagreed";
    std::cout << "{\"agreement\":{\"@type\":\"ZTE.CounterAgreement\","
              << "\"image_set_id\":" << json_escape(in.image_set_id) << ","
              << "\"status\":" << json_escape(status) << ","
              << "\"counter_ids\":" << json_ids(ids) << ","
              << "\"decided_at\":" << json_escape(in.decided_at) << "},"
              << "\"disagreement\":";
    if (agreed) {
      std::cout << "null}\n";
    } else {
      std::cout << "{\"@type\":\"ZTE.CounterDisagreement\","
                << "\"image_set_id\":" << json_escape(in.image_set_id) << ","
                << "\"counter_ids\":" << json_ids(ids) << ","
                << "\"summary\":\"occupancy WireBallot marks differ; no silent average\","
                << "\"detected_at\":" << json_escape(in.decided_at) << "}}\n";
    }
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
  return 0;
}
