package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
)

var hardDelete = map[string]struct{}{
	"HardDelete": {}, "HardDeleteVoter": {}, "PurgeVoter": {}, "EraseVoter": {},
}

var pngMagic = []byte{0x89, 'P', 'N', 'G'}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	_ = enc.Encode(v)
}

func errJSON(w http.ResponseWriter, status int, code, message string) {
	writeJSON(w, status, map[string]any{"@type": "ZTE.Error", "code": code, "message": message})
}

type server struct{ st *captureStore }

func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/health" {
		s.st.mu.Lock()
		n := len(s.st.hopper)
		caps := len(s.st.captures)
		s.st.mu.Unlock()
		writeJSON(w, http.StatusOK, map[string]any{
			"ok": true, "service": "capture", "runtime": "go",
			"imaging": "lab-hopper", "hopper_remaining": n, "captures": caps,
		})
		return
	}
	if strings.Contains(strings.ToLower(r.Header.Get("Content-Type")), "xml") {
		errJSON(w, http.StatusBadRequest, "xml_forbidden", "XML is not on the ZTE wire")
		return
	}
	if r.Method == http.MethodPut && r.URL.Path == "/objects" {
		s.putObject(w, r)
		return
	}
	if r.Method == http.MethodGet && strings.HasPrefix(r.URL.Path, "/objects/") {
		s.getObject(w, strings.TrimPrefix(r.URL.Path, "/objects/"))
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
	errJSON(w, http.StatusNotFound, "not_found", r.URL.Path)
}

func (s *server) putObject(w http.ResponseWriter, r *http.Request) {
	raw, err := io.ReadAll(r.Body)
	if err != nil || len(raw) < 4 || string(raw[:4]) != string(pngMagic) {
		errJSON(w, http.StatusBadRequest, "not_png", "object store ingest is PNG")
		return
	}
	dig := sha256Hex(raw)
	s.st.mu.Lock()
	s.st.objects[dig] = raw
	s.st.mu.Unlock()
	writeJSON(w, http.StatusOK, map[string]any{"object_store_id": dig, "png_sha256": dig})
}

func (s *server) getObject(w http.ResponseWriter, sha string) {
	s.st.mu.Lock()
	data, ok := s.st.objects[sha]
	s.st.mu.Unlock()
	if !ok {
		errJSON(w, http.StatusNotFound, "missing_object", sha)
		return
	}
	w.Header().Set("Content-Type", "image/png")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(data)
}

func (s *server) command(w http.ResponseWriter, r *http.Request, name string) {
	if _, bad := hardDelete[name]; bad {
		errJSON(w, http.StatusBadRequest, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.")
		return
	}
	raw, _ := io.ReadAll(r.Body)
	var wrap struct {
		Body map[string]any `json:"body"`
	}
	if len(raw) > 0 {
		if err := json.Unmarshal(raw, &wrap); err != nil {
			errJSON(w, http.StatusBadRequest, "bad_json", err.Error())
			return
		}
	}
	if wrap.Body == nil {
		wrap.Body = map[string]any{}
	}
	body := wrap.Body
	s.st.mu.Lock()
	defer s.st.mu.Unlock()
	switch name {
	case "LoadLabHopper":
		digests, _ := body["png_sha256s"].([]any)
		blobs := [][]byte{}
		for _, d := range digests {
			b, ok := s.st.objects[str(d)]
			if !ok {
				errJSON(w, http.StatusNotFound, "missing_object", str(d))
				return
			}
			blobs = append(blobs, b)
		}
		s.st.hopper = blobs
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "count": len(blobs)})
	case "ShuffleLabHopper":
		seed := strings.TrimSpace(str(body["seed"]))
		if seed == "" {
			errJSON(w, http.StatusBadRequest, "missing_seed", "body.seed required")
			return
		}
		if pages, ok := body["png_sha256s"].([]any); ok && len(pages) > 0 {
			blobs := [][]byte{}
			for _, d := range pages {
				b, ok := s.st.objects[str(d)]
				if !ok {
					errJSON(w, http.StatusNotFound, "missing_object", str(d))
					return
				}
				blobs = append(blobs, b)
			}
			s.st.hopper = blobs
		}
		s.st.hopper = permute(s.st.hopper, seed)
		order := make([]string, len(s.st.hopper))
		for i, p := range s.st.hopper {
			order[i] = sha256Hex(p)
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"accepted": true, "status": "accepted", "seed": seed, "order": order, "count": len(order),
		})
	case "ScanNext":
		role := str(body["scanner_role"])
		if role == "" {
			role = "a"
		}
		s.st.role = role
		source := strings.TrimSpace(str(body["source"]))
		if source == "" {
			source = "lab"
		}
		if source != "lab" {
			errJSON(w, http.StatusConflict, "no_"+source, "native capture HTTP is the lab hopper")
			return
		}
		if len(s.st.hopper) == 0 {
			errJSON(w, http.StatusConflict, "hopper_empty", "lab hopper is empty")
			return
		}
		png := s.st.hopper[0]
		s.st.hopper = s.st.hopper[1:]
		dig := sha256Hex(png)
		s.st.objects[dig] = png
		cap := map[string]any{
			"@type": "ZTE.ImageCapture", "device_id": "lab-hopper", "captured_at": utcNow(),
			"png_sha256": dig, "object_store_id": dig, "content_type": "image/png",
			"pair_id": "lab-pair", "scanner_role": role,
		}
		s.st.captures = append(s.st.captures, cap)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": cap})
	case "RecordImageCapture":
		digest := str(body["png_sha256"])
		if digest == "" {
			errJSON(w, http.StatusBadRequest, "missing_png", "body.png_sha256 required")
			return
		}
		png, ok := s.st.objects[digest]
		if !ok {
			errJSON(w, http.StatusNotFound, "missing_object", digest)
			return
		}
		if sha256Hex(png) != digest {
			errJSON(w, http.StatusConflict, "hash_mismatch", "bytes do not match png_sha256")
			return
		}
		cap := map[string]any{
			"@type": "ZTE.ImageCapture",
			"device_id": or(str(body["device_id"]), "manual"),
			"captured_at": or(str(body["captured_at"]), utcNow()),
			"png_sha256": digest, "object_store_id": digest, "content_type": "image/png",
			"pair_id": or(str(body["pair_id"]), "manual"),
			"scanner_role": or(str(body["scanner_role"]), "a"),
		}
		s.st.captures = append(s.st.captures, cap)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": cap})
	case "RecordCheckIn":
		pid := strings.TrimSpace(str(body["person_id"]))
		if pid == "" {
			errJSON(w, http.StatusBadRequest, "missing_person", "body.person_id required")
			return
		}
		if contains(s.st.checkIns, pid) {
			errJSON(w, http.StatusConflict, "duplicate_checkin", "person already checked in")
			return
		}
		s.st.checkIns = append(s.st.checkIns, pid)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "person_id": pid})
	case "RecordBallotIssued":
		pid := strings.TrimSpace(str(body["person_id"]))
		printed := strings.TrimSpace(str(body["printed_code"]))
		if pid == "" || printed == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "person_id and printed_code required")
			return
		}
		if !contains(s.st.checkIns, pid) {
			errJSON(w, http.StatusConflict, "not_checked_in", "RecordCheckIn first")
			return
		}
		for _, row := range s.st.issued {
			if str(row["printed_code"]) == printed {
				errJSON(w, http.StatusConflict, "duplicate_u", "that U was already issued")
				return
			}
		}
		rec := map[string]any{"@type": "ZTE.BallotIssued", "person_id": pid, "printed_code": printed, "issued_at": utcNow()}
		s.st.issued = append(s.st.issued, rec)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
	case "RecordWalkaway":
		pid := strings.TrimSpace(str(body["person_id"]))
		if pid == "" {
			errJSON(w, http.StatusBadRequest, "missing_person", "body.person_id required")
			return
		}
		if !contains(s.st.checkIns, pid) {
			errJSON(w, http.StatusConflict, "not_checked_in", "RecordCheckIn first")
			return
		}
		if !contains(s.st.walkaways, pid) {
			s.st.walkaways = append(s.st.walkaways, pid)
		}
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "person_id": pid})
	case "RecordSheetVoid":
		printed := strings.TrimSpace(str(body["printed_code"]))
		reason := strings.TrimSpace(str(body["reason"]))
		if printed == "" {
			errJSON(w, http.StatusBadRequest, "missing_u", "body.printed_code required")
			return
		}
		if reason != "spoil" && reason != "void" && reason != "fleeing" {
			errJSON(w, http.StatusBadRequest, "bad_reason", "reason is spoil, void, or fleeing")
			return
		}
		found := false
		for _, row := range s.st.issued {
			if str(row["printed_code"]) == printed {
				found = true
				break
			}
		}
		if !found {
			errJSON(w, http.StatusNotFound, "unknown_sheet", "RecordBallotIssued first")
			return
		}
		rec := map[string]any{"@type": "ZTE.SheetVoid", "printed_code": printed, "reason": reason, "voided_at": utcNow()}
		s.st.voids = append(s.st.voids, rec)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
	case "RecordProvisionalHeld":
		pid := strings.TrimSpace(str(body["person_id"]))
		if pid == "" {
			errJSON(w, http.StatusBadRequest, "missing_person", "body.person_id required")
			return
		}
		if !contains(s.st.checkIns, pid) {
			errJSON(w, http.StatusConflict, "not_checked_in", "RecordCheckIn first")
			return
		}
		if !contains(s.st.provisionals, pid) {
			s.st.provisionals = append(s.st.provisionals, pid)
		}
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "person_id": pid})
	case "RecordUnusedStock":
		n, ok := asInt(body["count"])
		if !ok || n < 0 {
			errJSON(w, http.StatusBadRequest, "bad_count", "body.count required")
			return
		}
		s.st.unused = n
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "count": n})
	case "RecordImageSubstitution":
		orig := strings.TrimSpace(str(body["original_png_sha256"]))
		cleaned := strings.TrimSpace(str(body["cleaned_png_sha256"]))
		if orig == "" || cleaned == "" {
			errJSON(w, http.StatusBadRequest, "missing_png", "body.original_png_sha256 and cleaned_png_sha256 required")
			return
		}
		if _, ok := s.st.objects[orig]; !ok {
			errJSON(w, http.StatusNotFound, "missing_object", orig)
			return
		}
		if _, ok := s.st.objects[cleaned]; !ok {
			errJSON(w, http.StatusNotFound, "missing_object", cleaned)
			return
		}
		for _, ex := range s.st.substitutions {
			if str(ex["original_png_sha256"]) == orig && str(ex["cleaned_png_sha256"]) == cleaned {
				writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": ex})
				return
			}
		}
		rec := map[string]any{
			"@type": "ZTE.ImageSubstitution", "original_png_sha256": orig, "cleaned_png_sha256": cleaned,
			"substituted_at": or(str(body["substituted_at"]), utcNow()),
			"ballot_id": body["ballot_id"],
			"note": "Original is never deleted; public sees cleaned only.",
		}
		s.st.substitutions = append(s.st.substitutions, rec)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "body": rec})
	default:
		errJSON(w, http.StatusNotFound, "unknown_command", "no handler for "+name)
	}
}

func (s *server) query(w http.ResponseWriter, r *http.Request, name string) {
	switch name {
	case "ListCaptures":
		writeJSON(w, http.StatusOK, map[string]any{
			"body": map[string]any{"@type": "ZTE.CaptureList", "captures": s.st.captures},
		})
	case "ScannerCapabilities":
		writeJSON(w, http.StatusOK, map[string]any{"body": map[string]any{
			"@type": "ZTE.ScannerCapabilities", "device_id": "lab-hopper",
			"make_and_model": "lab-hopper", "document_formats": []string{"image/png"},
			"input_sources": []string{"Lab"}, "x_resolutions": []int{300}, "has_totals": false,
		}})
	case "ImageSet":
		writeJSON(w, http.StatusOK, map[string]any{"body": map[string]any{
			"@type": "ZTE.ImageSet", "commitments": s.st.commitments,
			"disagreements": s.st.disagreements, "stray_marks": s.st.strays,
			"duplicate_sheets": s.st.duplicates, "bad_signatures": s.st.badSigs,
			"substitutions": s.st.substitutions,
		}})
	case "PrecinctClose":
		writeJSON(w, http.StatusOK, map[string]any{"body": precinctCloseJSON(s.st)})
	default:
		errJSON(w, http.StatusNotFound, "unknown_query", "no handler for "+name)
	}
}

func or(a, b string) string {
	if a != "" {
		return a
	}
	return b
}

func asInt(v any) (int, bool) {
	switch t := v.(type) {
	case float64:
		return int(t), true
	case int:
		return t, true
	case json.Number:
		n, err := t.Int64()
		return int(n), err == nil
	default:
		return 0, false
	}
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8001", "host:port")
	flag.Parse()
	ln, err := net.Listen("tcp", *listen)
	if err != nil {
		panic(err)
	}
	fmt.Printf("READY %s\n", ln.Addr().String())
	srv := &http.Server{Handler: &server{st: newCaptureStore()}}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
