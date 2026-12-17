package main

import (
	"crypto/rand"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"time"

	timer "zte-timer"
)

var hardDelete = map[string]struct{}{
	"HardDelete": {}, "HardDeleteVoter": {}, "PurgeVoter": {}, "EraseVoter": {},
}

func utcNow() string {
	return time.Now().UTC().Format("2006-01-02T15:04:05Z")
}

func uuidv7() string {
	var b [16]byte
	_, _ = rand.Read(b[:])
	ms := time.Now().UnixMilli()
	b[0] = byte(ms >> 40)
	b[1] = byte(ms >> 32)
	b[2] = byte(ms >> 24)
	b[3] = byte(ms >> 16)
	b[4] = byte(ms >> 8)
	b[5] = byte(ms)
	b[6] = (b[6] & 0x0F) | 0x70
	b[8] = (b[8] & 0x3F) | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", b[0:4], b[4:6], b[6:8], b[8:10], b[10:])
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	_ = enc.Encode(v)
}

func errJSON(w http.ResponseWriter, status int, code, message string, extra map[string]any) {
	body := map[string]any{"@type": "ZTE.Error", "code": code, "message": message}
	for k, v := range extra {
		body[k] = v
	}
	writeJSON(w, status, body)
}

type store struct {
	mu            sync.Mutex
	counting      string
	reports       []map[string]any
	samples       map[string]map[string]any
	biases        map[string]map[string]any
	comparisons   map[string]map[string]any
	discrepancies map[string]map[string]any
	paperSplits   map[string]map[string]any
	tampers       map[string]map[string]any
}

func (s *store) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/health" {
		writeJSON(w, http.StatusOK, map[string]any{
			"ok": true, "service": "audit", "runtime": "go",
			"reports": len(s.reports), "rla_samples": len(s.samples),
		})
		return
	}
	if strings.Contains(strings.ToLower(r.Header.Get("Content-Type")), "xml") {
		errJSON(w, http.StatusBadRequest, "xml_forbidden", "XML is not on the ZTE wire", nil)
		return
	}
	if strings.HasPrefix(r.URL.Path, "/commands/") && r.Method == http.MethodPost {
		s.command(w, r, strings.TrimPrefix(r.URL.Path, "/commands/"))
		return
	}
	if strings.HasPrefix(r.URL.Path, "/queries/") && r.Method == http.MethodGet {
		w.Header().Set("Cache-Control", "no-store")
		s.query(w, r, strings.TrimPrefix(r.URL.Path, "/queries/"))
		return
	}
	errJSON(w, http.StatusNotFound, "not_found", r.URL.Path, nil)
}

func (s *store) command(w http.ResponseWriter, r *http.Request, name string) {
	if _, bad := hardDelete[name]; bad {
		errJSON(w, http.StatusBadRequest, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.", nil)
		return
	}
	raw, _ := io.ReadAll(r.Body)
	var wrap struct {
		Body map[string]any `json:"body"`
	}
	if len(raw) > 0 {
		if err := json.Unmarshal(raw, &wrap); err != nil {
			errJSON(w, http.StatusBadRequest, "bad_json", err.Error(), nil)
			return
		}
	}
	if wrap.Body == nil {
		wrap.Body = map[string]any{}
	}
	body := wrap.Body
	s.mu.Lock()
	defer s.mu.Unlock()
	switch name {
	case "SubmitObserverReport":
		precinct := strings.TrimSpace(str(body["precinct_id"]))
		party := strings.TrimSpace(str(body["party_id"]))
		text := strings.TrimSpace(str(body["text"]))
		if precinct == "" || party == "" || text == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.precinct_id, party_id, and text required", nil)
			return
		}
		rec := map[string]any{
			"@type": "ZTE.ObserverReport", "id": uuidv7(), "precinct_id": precinct,
			"party_id": party, "text": text, "submitted_at": or(str(body["submitted_at"]), utcNow()),
		}
		if cat := strings.TrimSpace(str(body["category"])); cat != "" {
			rec["category"] = cat
		}
		s.reports = append(s.reports, rec)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
	case "DrawRLASample":
		seed := strings.TrimSpace(str(body["seed"]))
		setID := strings.TrimSpace(str(body["image_set_id"]))
		ids := strList(body["ids"])
		alpha, aok := asFloat(body["alpha"])
		margin, mok := asFloat(body["diluted_margin"])
		if !aok || !mok {
			errJSON(w, http.StatusBadRequest, "missing_knob", "body.alpha and diluted_margin required", nil)
			return
		}
		if seed == "" || setID == "" || len(ids) == 0 {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.seed, image_set_id, and ids required", nil)
			return
		}
		unique := uniqueIDs(ids)
		need, err := comparisonN(alpha, margin, len(unique))
		if err != nil {
			errJSON(w, http.StatusBadRequest, err.Error(), err.Error(), nil)
			return
		}
		size := need
		if body["n"] != nil {
			n, ok := asInt(body["n"])
			if !ok {
				errJSON(w, http.StatusBadRequest, "bad_n", "body.n must be an integer", nil)
				return
			}
			if n < 1 {
				errJSON(w, http.StatusBadRequest, "bad_n", "bad_n", nil)
				return
			}
			if n < need {
				errJSON(w, http.StatusBadRequest, "under_sample", "under_sample", nil)
				return
			}
			size = n
			if size > len(unique) {
				size = len(unique)
			}
		}
		order := permuteRLA(unique, seed)[:size]
		rec := map[string]any{
			"@type": "ZTE.RLASample", "id": uuidv7(), "image_set_id": setID, "seed": seed,
			"alpha": alpha, "diluted_margin": margin, "n": size, "order": order,
			"order_sha256": orderSHA(order), "as_of": utcNow(),
		}
		if cid := strings.TrimSpace(str(body["contest_id"])); cid != "" {
			rec["contest_id"] = cid
		}
		if claimed := strList(body["order"]); claimed != nil {
			if !equalStr(claimed, order) {
				bias := s.biases[setID]
				if bias == nil {
					bias = map[string]any{
						"@type": "ZTE.RLASampleBias", "image_set_id": setID, "seed": seed, "detected_at": utcNow(),
					}
					s.biases[setID] = bias
				}
				errJSON(w, http.StatusConflict, "biased_sample", "claimed order does not match public seed", map[string]any{"body": bias})
				return
			}
		}
		for _, ex := range s.samples {
			if str(ex["image_set_id"]) == setID && str(ex["seed"]) == seed {
				if str(ex["order_sha256"]) == str(rec["order_sha256"]) {
					writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": ex})
					return
				}
				errJSON(w, http.StatusConflict, "duplicate_sample", "that seed already drew this set", nil)
				return
			}
		}
		s.samples[str(rec["id"])] = rec
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
	case "ExpandRLASample":
		sid := strings.TrimSpace(str(body["id"]))
		ids := strList(body["ids"])
		extra, ok := asInt(body["extra"])
		if !ok {
			errJSON(w, http.StatusBadRequest, "bad_n", "body.extra required", nil)
			return
		}
		rec := s.samples[sid]
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_sample", sid, nil)
			return
		}
		if extra < 1 {
			errJSON(w, http.StatusBadRequest, "bad_n", "bad_n", nil)
			return
		}
		if len(ids) == 0 {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.ids is the committed universe", nil)
			return
		}
		unique := uniqueIDs(ids)
		full := permuteRLA(unique, str(rec["seed"]))
		have := strList(rec["order"])
		haveSet := map[string]struct{}{}
		for _, h := range have {
			haveSet[h] = struct{}{}
		}
		take := []string{}
		for _, x := range full {
			if _, ok := haveSet[x]; ok {
				continue
			}
			take = append(take, x)
			if len(take) >= extra {
				break
			}
		}
		order := append(have, take...)
		out := copyMap(rec)
		out["n"] = len(order)
		out["order"] = order
		out["order_sha256"] = orderSHA(order)
		out["expanded"] = true
		out["as_of"] = utcNow()
		s.samples[sid] = out
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": out})
	case "RecordRLAComparison":
		if body["cvr_wire"] != nil {
			errJSON(w, http.StatusBadRequest, "clerk_cvr_forbidden", "occupancy bits come from CounterAgreement, not the command body", nil)
			return
		}
		sid := strings.TrimSpace(str(body["sample_id"]))
		ballotID := strings.TrimSpace(str(body["ballot_id"]))
		paper, _ := body["paper_marks"].([]any)
		rec := s.samples[sid]
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_sample", sid, nil)
			return
		}
		if ballotID == "" || paper == nil {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.sample_id, ballot_id, and paper_marks required", nil)
			return
		}
		order := strList(rec["order"])
		found := false
		for _, x := range order {
			if x == ballotID {
				found = true
				break
			}
		}
		if !found {
			errJSON(w, http.StatusBadRequest, "not_in_sample", ballotID, nil)
			return
		}
		setID := str(rec["image_set_id"])
		cvr, code := s.lookupWire(setID, ballotID)
		if code != "" {
			status := http.StatusConflict
			if code == "unknown_occupancy_sheet" {
				status = http.StatusNotFound
			}
			errJSON(w, status, code, code, nil)
			return
		}
		if len(paper) < 2 {
			errJSON(w, http.StatusBadRequest, "need_two_readers", "need_two_readers", nil)
			return
		}
		out := comparePaper(rec, ballotID, cvr, paper, utcNow())
		key := sid + ":" + ballotID
		if existing := s.comparisons[key]; existing != nil {
			if str(existing["status"]) == str(out["status"]) {
				if out["disagreement"] != nil {
					code := "paper_disagreement"
					if str(out["status"]) == "cvr_mismatch" {
						code = "rla_discrepancy"
					}
					dis, _ := existing["disagreement"].(map[string]any)
					errJSON(w, http.StatusConflict, code, str(dis["summary"]), map[string]any{"body": existing["disagreement"]})
					return
				}
				writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": existing})
				return
			}
			errJSON(w, http.StatusConflict, "duplicate_comparison", "that sheet already compared differently", nil)
			return
		}
		s.comparisons[key] = out
		if str(out["status"]) == "cvr_mismatch" {
			s.discrepancies[key] = out["disagreement"].(map[string]any)
			errJSON(w, http.StatusConflict, "rla_discrepancy", str(out["disagreement"].(map[string]any)["summary"]), map[string]any{"body": out["disagreement"]})
			return
		}
		if str(out["status"]) == "paper_disagreed" {
			s.paperSplits[key] = out["disagreement"].(map[string]any)
			errJSON(w, http.StatusConflict, "paper_disagreement", str(out["disagreement"].(map[string]any)["summary"]), map[string]any{"body": out["disagreement"]})
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": out})
	default:
		errJSON(w, http.StatusNotFound, "unknown_command", "no handler for "+name, nil)
	}
}

func (s *store) lookupWire(setID, ballotID string) (map[string]any, string) {
	if s.counting == "" {
		return nil, "no_agreed_occupancy"
	}
	s.mu.Unlock()
	resp, err := http.Get(strings.TrimRight(s.counting, "/") + "/queries/OccupancyWires?id=" + setID)
	s.mu.Lock()
	if err != nil {
		return nil, "no_agreed_occupancy"
	}
	defer resp.Body.Close()
	raw, _ := io.ReadAll(resp.Body)
	var doc map[string]any
	_ = json.Unmarshal(raw, &doc)
	if resp.StatusCode != 200 {
		code, _ := doc["code"].(string)
		if code == "" {
			code = "no_agreed_occupancy"
		}
		return nil, code
	}
	body, _ := doc["body"].(map[string]any)
	wires, _ := body["wires"].([]any)
	for _, w := range wires {
		m, _ := w.(map[string]any)
		if str(m["ballot_id"]) == ballotID {
			return m, ""
		}
	}
	return nil, "unknown_occupancy_sheet"
}

func comparePaper(rec map[string]any, ballotID string, cvr map[string]any, paper []any, stamp string) map[string]any {
	fps := []string{}
	actors := []any{}
	for _, row := range paper {
		m, _ := row.(map[string]any)
		actors = append(actors, m["actor_id"])
		wire, _ := m["wire"].(map[string]any)
		if wire == nil {
			wire = map[string]any{}
		}
		fps = append(fps, occupancyFP(wire))
	}
	cvrFP := occupancyFP(cvr)
	if fps[0] != fps[1] {
		return map[string]any{
			"status": "paper_disagreed", "ballot_id": ballotID, "sample_id": rec["id"],
			"disagreement": map[string]any{
				"@type": "ZTE.RLAPaperDisagreement", "sample_id": rec["id"], "ballot_id": ballotID,
				"actor_ids": actors, "summary": "paper readers differ; no silent majority", "detected_at": stamp,
			},
		}
	}
	if fps[0] != cvrFP {
		return map[string]any{
			"status": "cvr_mismatch", "ballot_id": ballotID, "sample_id": rec["id"],
			"disagreement": map[string]any{
				"@type": "ZTE.RLADiscrepancy", "sample_id": rec["id"], "ballot_id": ballotID,
				"summary": "paper occupancy differs from CVR; expand is a command", "detected_at": stamp,
			},
		}
	}
	return map[string]any{"status": "match", "ballot_id": ballotID, "sample_id": rec["id"], "disagreement": nil, "decided_at": stamp}
}

func (s *store) query(w http.ResponseWriter, r *http.Request, name string) {
	id := strings.TrimSpace(r.URL.Query().Get("id"))
	s.mu.Lock()
	defer s.mu.Unlock()
	switch name {
	case "ObserverReportIndex":
		asOf := utcNow()
		if len(s.reports) > 0 {
			asOf = str(s.reports[len(s.reports)-1]["submitted_at"])
		}
		counts := map[string]map[string]any{}
		for _, rec := range s.reports {
			p, party := str(rec["precinct_id"]), str(rec["party_id"])
			key := p + "\x00" + party
			if counts[key] == nil {
				counts[key] = map[string]any{"precinct_id": p, "party_id": party, "count": 0}
			}
			counts[key]["count"] = counts[key]["count"].(int) + 1
		}
		rows := []map[string]any{}
		for _, v := range counts {
			rows = append(rows, v)
		}
		if id != "" {
			filtered := []map[string]any{}
			n := 0
			for _, row := range rows {
				if str(row["precinct_id"]) == id {
					filtered = append(filtered, row)
					n += row["count"].(int)
				}
			}
			if len(filtered) == 0 {
				errJSON(w, http.StatusNotFound, "unknown_precinct", id, nil)
				return
			}
			writeJSON(w, http.StatusOK, map[string]any{"body": map[string]any{
				"@type": "ZTE.ObserverReportIndex", "as_of": asOf, "rows": filtered, "report_count": n,
			}})
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": map[string]any{
			"@type": "ZTE.ObserverReportIndex", "as_of": asOf, "rows": rows, "report_count": len(s.reports),
		}})
	case "RLASample":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the sample or image_set_id", nil)
			return
		}
		rec := s.samples[id]
		if rec == nil {
			for _, v := range s.samples {
				if str(v["image_set_id"]) == id {
					rec = v
					break
				}
			}
		}
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_sample", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	case "RLASampleBias":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the image_set_id", nil)
			return
		}
		rec := s.biases[id]
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_bias", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	case "RLADiscrepancy":
		rec := s.discrepancies[id]
		if rec == nil {
			for _, v := range s.discrepancies {
				if str(v["ballot_id"]) == id {
					rec = v
					break
				}
			}
		}
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_discrepancy", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	case "RLAPaperDisagreement":
		rec := s.paperSplits[id]
		if rec == nil {
			for _, v := range s.paperSplits {
				if str(v["ballot_id"]) == id {
					rec = v
					break
				}
			}
		}
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_paper_disagreement", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	case "OccupancyTamper":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the image_set_id", nil)
			return
		}
		rec := s.tampers[id]
		if rec == nil {
			errJSON(w, http.StatusNotFound, "unknown_tamper", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	default:
		errJSON(w, http.StatusNotFound, "unknown_query", "no handler for "+name, nil)
	}
}

func str(v any) string {
	if v == nil {
		return ""
	}
	s, _ := v.(string)
	return s
}

func or(a, b string) string {
	if a != "" {
		return a
	}
	return b
}

func equalStr(a, b []string) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}

func copyMap(m map[string]any) map[string]any {
	out := map[string]any{}
	for k, v := range m {
		out[k] = v
	}
	return out
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8003", "host:port")
	counting := flag.String("counting", "", "counting base URL")
	flag.Parse()
	st := &store{
		counting:      *counting,
		samples:       map[string]map[string]any{},
		biases:        map[string]map[string]any{},
		comparisons:   map[string]map[string]any{},
		discrepancies: map[string]map[string]any{},
		paperSplits:   map[string]map[string]any{},
		tampers:       map[string]map[string]any{},
	}
	ln, err := net.Listen("tcp", *listen)
	if err != nil {
		panic(err)
	}
	fmt.Printf("READY %s\n", ln.Addr().String())
	srv := &http.Server{Handler: timer.Wrap(timer.NewRegistry(), st)}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
