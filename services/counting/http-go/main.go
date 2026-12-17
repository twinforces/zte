// Counting CQRS HTTP in Go. Same JSON as the Python first copy.
// Python remains the harness. This process is what should sit under load.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"time"
)

var hardDelete = map[string]struct{}{
	"HardDelete": {}, "HardDeleteVoter": {}, "PurgeVoter": {}, "EraseVoter": {},
}

type report struct {
	CounterID               string `json:"counter_id"`
	ImageSetID              string `json:"image_set_id"`
	Wires                   []any  `json:"wires"`
	CVR                     string `json:"cvr_report_sha256"`
	ERR                     string `json:"contest_result_sha256"`
	Log                     string `json:"interpretation_log_sha256"`
	CompletedAt             string `json:"completed_at"`
}

type store struct {
	mu            sync.Mutex
	reports       map[string][]report
	agreements    map[string]map[string]any
	disagreements map[string]map[string]any
	wires         map[string][]any
	disagreed     map[string]bool
	shuffles      map[string]map[string]any
	mulligans     []map[string]any
}

func utcNow() string {
	return time.Now().UTC().Format("2006-01-02T15:04:05Z")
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

func (s *store) serveHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/health" {
		writeJSON(w, http.StatusOK, map[string]any{
			"ok":            true,
			"service":       "counting",
			"runtime":       "go",
			"observability": "Null",
		})
		return
	}
	ct := r.Header.Get("Content-Type")
	if strings.Contains(strings.ToLower(ct), "xml") {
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
	raw, err := io.ReadAll(r.Body)
	if err != nil {
		errJSON(w, http.StatusBadRequest, "bad_body", err.Error(), nil)
		return
	}
	var wrap struct {
		Body json.RawMessage `json:"body"`
	}
	if err := json.Unmarshal(raw, &wrap); err != nil {
		errJSON(w, http.StatusBadRequest, "bad_json", err.Error(), nil)
		return
	}
	switch name {
	case "RecordCounterReport":
		s.recordReport(w, wrap.Body)
	case "RecordVirtualShuffle":
		s.recordShuffle(w, wrap.Body)
	case "TriggerMulligan":
		s.recordMulligan(w, wrap.Body)
	default:
		errJSON(w, http.StatusNotFound, "unknown_command", "no handler for "+name, nil)
	}
}

func (s *store) recordReport(w http.ResponseWriter, raw json.RawMessage) {
	var body report
	if err := json.Unmarshal(raw, &body); err != nil {
		errJSON(w, http.StatusBadRequest, "bad_json", err.Error(), nil)
		return
	}
	body.CounterID = strings.TrimSpace(body.CounterID)
	body.ImageSetID = strings.TrimSpace(body.ImageSetID)
	if body.CounterID == "" || body.ImageSetID == "" {
		errJSON(w, http.StatusBadRequest, "missing_field", "body.counter_id and body.image_set_id required", nil)
		return
	}
	if body.Wires == nil && (body.CVR == "" || body.ERR == "" || body.Log == "") {
		errJSON(w, http.StatusBadRequest, "missing_payload", "body.wires or NIST hashes required", nil)
		return
	}
	if body.CompletedAt == "" {
		body.CompletedAt = utcNow()
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	bucket := s.reports[body.ImageSetID]
	for _, existing := range bucket {
		if existing.CounterID == body.CounterID {
			if samePayload(existing, body) {
				writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": existing})
				return
			}
			errJSON(w, http.StatusConflict, "duplicate_counter", "that counter already reported a different payload", nil)
			return
		}
	}
	if len(bucket) >= 3 {
		errJSON(w, http.StatusConflict, "triple_full", "already have three counters for this set", nil)
		return
	}
	bucket = append(bucket, body)
	s.reports[body.ImageSetID] = bucket
	if len(bucket) < 3 {
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": body})
		return
	}
	stamp := utcNow()
	agr, dis, err := decideAgreement(bucket, body.ImageSetID, stamp)
	if err != nil {
		s.reports[body.ImageSetID] = bucket[:len(bucket)-1]
		errJSON(w, http.StatusBadRequest, "missing_payload", err.Error(), nil)
		return
	}
	s.agreements[body.ImageSetID] = agr
	if dis != nil {
		s.disagreements[body.ImageSetID] = dis
		s.disagreed[body.ImageSetID] = true
		errJSON(w, http.StatusConflict, "counter_disagreement", "counters disagree; no silent average", map[string]any{"body": dis})
		return
	}
	if bucket[0].Wires != nil {
		s.wires[body.ImageSetID] = bucket[0].Wires
		doc := occupancyWiresDoc(body.ImageSetID, bucket[0].Wires, stamp)
		agr["occupancy_sha256"] = doc["wires_sha256"]
		s.agreements[body.ImageSetID] = agr
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"accepted":  true,
		"status":    "accepted",
		"body":      body,
		"agreement": agr,
	})
}

func samePayload(a, b report) bool {
	aw, _ := json.Marshal(a.Wires)
	bw, _ := json.Marshal(b.Wires)
	return string(aw) == string(bw) && a.CVR == b.CVR && a.ERR == b.ERR && a.Log == b.Log
}

func (s *store) recordShuffle(w http.ResponseWriter, raw json.RawMessage) {
	var body struct {
		Seed       string            `json:"seed"`
		CounterID  string            `json:"counter_id"`
		ImageSetID string            `json:"image_set_id"`
		ShuffledAt string            `json:"shuffled_at"`
		Items      []json.RawMessage `json:"items"`
	}
	if err := json.Unmarshal(raw, &body); err != nil {
		errJSON(w, http.StatusBadRequest, "bad_json", err.Error(), nil)
		return
	}
	if strings.TrimSpace(body.Seed) == "" || strings.TrimSpace(body.CounterID) == "" || strings.TrimSpace(body.ImageSetID) == "" {
		errJSON(w, http.StatusBadRequest, "missing_field", "body.seed, counter_id, and image_set_id required", nil)
		return
	}
	if len(body.Items) == 0 {
		errJSON(w, http.StatusBadRequest, "missing_items", "body.items is the committed set", nil)
		return
	}
	at := body.ShuffledAt
	if at == "" {
		at = utcNow()
	}
	out := virtualShuffle(body.Items, body.Seed, body.CounterID, body.ImageSetID, at)
	rec := out["record"].(map[string]any)
	key := body.ImageSetID + ":" + body.CounterID
	s.mu.Lock()
	defer s.mu.Unlock()
	if existing, ok := s.shuffles[key]; ok {
		if fmt.Sprint(existing["order_sha256"]) == fmt.Sprint(rec["order_sha256"]) && fmt.Sprint(existing["seed"]) == body.Seed {
			writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": existing})
			return
		}
		errJSON(w, http.StatusConflict, "duplicate_shuffle", "that counter already shuffled this set differently", nil)
		return
	}
	s.shuffles[key] = rec
	writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec, "items": out["items"]})
}

func (s *store) recordMulligan(w http.ResponseWriter, raw json.RawMessage) {
	var body struct {
		Reason     string `json:"reason"`
		ContestID  string `json:"contest_id"`
		ImageSetID string `json:"image_set_id"`
	}
	if err := json.Unmarshal(raw, &body); err != nil {
		errJSON(w, http.StatusBadRequest, "bad_json", err.Error(), nil)
		return
	}
	if strings.TrimSpace(body.Reason) == "" {
		errJSON(w, http.StatusBadRequest, "missing_reason", "body.reason required", nil)
		return
	}
	rec := map[string]any{"@type": "ZTE.Mulligan", "reason": body.Reason, "recorded_at": utcNow()}
	if body.ContestID != "" {
		rec["contest_id"] = body.ContestID
	}
	if body.ImageSetID != "" {
		rec["image_set_id"] = body.ImageSetID
	}
	s.mu.Lock()
	s.mulligans = append(s.mulligans, rec)
	s.mu.Unlock()
	writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
}

func (s *store) query(w http.ResponseWriter, r *http.Request, name string) {
	id := strings.TrimSpace(r.URL.Query().Get("id"))
	s.mu.Lock()
	defer s.mu.Unlock()
	switch name {
	case "CounterAgreement":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the image_set_id", nil)
			return
		}
		agr, ok := s.agreements[id]
		if !ok {
			n := len(s.reports[id])
			errJSON(w, http.StatusConflict, "incomplete_triple", fmt.Sprintf("need three reports; have %d", n), nil)
			return
		}
		payload := map[string]any{"body": agr}
		if dis, ok := s.disagreements[id]; ok {
			payload["disagreement"] = dis
		}
		writeJSON(w, http.StatusOK, payload)
	case "CounterDisagreement":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the image_set_id", nil)
			return
		}
		dis, ok := s.disagreements[id]
		if !ok {
			errJSON(w, http.StatusNotFound, "unknown_disagreement", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": dis})
	case "OccupancyWires":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the image_set_id", nil)
			return
		}
		if s.disagreed[id] {
			errJSON(w, http.StatusConflict, "counter_disagreement", "counters disagree; no occupancy to audit", nil)
			return
		}
		wires, ok := s.wires[id]
		if !ok {
			errJSON(w, http.StatusConflict, "no_agreed_occupancy", "need three matching occupancy reports", nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": occupancyWiresDoc(id, wires, utcNow())})
	case "VirtualShuffle":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is image_set_id:counter_id", nil)
			return
		}
		rec, ok := s.shuffles[id]
		if !ok {
			for _, v := range s.shuffles {
				if fmt.Sprint(v["image_set_id"]) == id {
					rec, ok = v, true
					break
				}
			}
		}
		if !ok {
			errJSON(w, http.StatusNotFound, "unknown_shuffle", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": rec})
	case "Mulligan":
		if len(s.mulligans) == 0 {
			errJSON(w, http.StatusNotFound, "unknown_mulligan", id, nil)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"body": s.mulligans[len(s.mulligans)-1]})
	default:
		errJSON(w, http.StatusNotFound, "unknown_query", "no handler for "+name, nil)
	}
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8002", "host:port")
	flag.Parse()
	st := &store{
		reports:       map[string][]report{},
		agreements:    map[string]map[string]any{},
		disagreements: map[string]map[string]any{},
		wires:         map[string][]any{},
		disagreed:     map[string]bool{},
		shuffles:      map[string]map[string]any{},
	}
	ln, err := net.Listen("tcp", *listen)
	if err != nil {
		panic(err)
	}
	fmt.Printf("READY %s\n", ln.Addr().String())
	srv := &http.Server{Handler: http.HandlerFunc(st.serveHTTP)}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
