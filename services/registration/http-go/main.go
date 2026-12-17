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

type server struct {
	ledger *ledger
}

func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/health" {
		writeJSON(w, http.StatusOK, map[string]any{
			"ok":      true,
			"service": "registration",
			"runtime": "go",
			"ledger":  "memory",
		})
		return
	}
	if xmlForbidden(w, r) {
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

func (s *server) command(w http.ResponseWriter, r *http.Request, name string) {
	if _, bad := hardDelete[name]; bad {
		errJSON(w, http.StatusBadRequest, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.")
		return
	}
	raw, err := io.ReadAll(r.Body)
	if err != nil {
		errJSON(w, http.StatusBadRequest, "bad_body", err.Error())
		return
	}
	var env struct {
		Meta map[string]any `json:"meta"`
		Body map[string]any `json:"body"`
	}
	if len(raw) > 0 {
		if err := json.Unmarshal(raw, &env); err != nil {
			errJSON(w, http.StatusBadRequest, "bad_json", err.Error())
			return
		}
	}
	if env.Body == nil {
		env.Body = map[string]any{}
	}
	if env.Meta == nil {
		env.Meta = map[string]any{}
	}
	idem := str(env.Meta["idempotency_key"])
	actor := str(env.Meta["actor_key_id"])
	s.ledger.mu.Lock()
	defer s.ledger.mu.Unlock()
	if idem != "" {
		if prior, ok := s.ledger.idem[idem]; ok {
			writeJSON(w, http.StatusOK, prior)
			return
		}
	}
	seat := s.ledger.seatFor(actor)
	needsSeat := map[string]bool{
		"RegisterVoter": true, "SoftDeleteVoter": true, "EndorsePending": true, "PublishRollCutoff": true,
	}
	if needsSeat[name] && seat == "" {
		errJSON(w, http.StatusUnauthorized, "unknown_actor", "actor_key_id is not an enrolled seat")
		return
	}
	switch name {
	case "RegisterVoter":
		for _, f := range []string{"given_name", "family_name", "precinct_id"} {
			if str(env.Body[f]) == "" {
				errJSON(w, http.StatusBadRequest, "missing_field", "body."+f+" required")
				return
			}
		}
		writeJSON(w, http.StatusOK, s.ledger.propose(name, env.Body, seat, actor, idem, false))
	case "SoftDeleteVoter":
		if str(env.Body["record_id"]) == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.record_id required")
			return
		}
		writeJSON(w, http.StatusOK, s.ledger.propose(name, env.Body, seat, actor, idem, true))
	case "EndorsePending":
		pid := str(env.Body["proposal_id"])
		if pid == "" {
			errJSON(w, http.StatusBadRequest, "missing_proposal", "body.proposal_id required")
			return
		}
		out, status, code := s.ledger.endorse(pid, seat, actor, idem)
		if code == "not_found" {
			errJSON(w, status, code, "no such proposal")
			return
		}
		if code == "not_pending" {
			errJSON(w, status, code, "proposal already decided")
			return
		}
		if code == "duplicate_seat" {
			errJSON(w, status, code, "this seat already signed")
			return
		}
		if code != "" {
			errJSON(w, status, code, "apply failed")
			return
		}
		writeJSON(w, http.StatusOK, out)
	case "PublishRollCutoff":
		at := str(env.Body["cutoff_at"])
		if at == "" {
			errJSON(w, http.StatusBadRequest, "missing_cutoff", "body.cutoff_at required")
			return
		}
		s.ledger.freeze(at)
		tx := uuidv7()
		out := map[string]any{"accepted": true, "ledger_tx_id": tx}
		if idem != "" {
			s.ledger.idem[idem] = out
		}
		writeJSON(w, http.StatusOK, out)
	default:
		errJSON(w, http.StatusNotFound, "unknown_command", "no handler for "+name)
	}
}

func (s *server) query(w http.ResponseWriter, r *http.Request, name string) {
	id := strings.TrimSpace(r.URL.Query().Get("id"))
	precinct := strings.TrimSpace(r.URL.Query().Get("precinct_id"))
	actor := r.Header.Get("X-ZTE-Actor-Key-Id")
	asOf := utcNow()
	s.ledger.mu.Lock()
	defer s.ledger.mu.Unlock()
	switch name {
	case "LastNameFrequencies":
		rows := []map[string]any{}
		for _, row := range s.ledger.freq(func(v *voter) string { return v.Family }) {
			rows = append(rows, map[string]any{"lastname": row["name"], "count": row["count"]})
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  map[string]any{"@type": "ZTE.LastNameFrequencyReport", "as_of": asOf, "rows": rows},
		})
	case "FirstNameFrequencies":
		rows := []map[string]any{}
		for _, row := range s.ledger.freq(func(v *voter) string { return v.Given }) {
			rows = append(rows, map[string]any{"firstname": row["name"], "count": row["count"]})
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  map[string]any{"@type": "ZTE.FirstNameFrequencyReport", "as_of": asOf, "rows": rows},
		})
	case "PublicAggregates":
		active, removed := 0, 0
		for _, v := range s.ledger.voters {
			if v.Valid {
				active++
			} else {
				removed++
			}
		}
		cutoff := any(nil)
		if s.ledger.cutoff != "" {
			cutoff = s.ledger.cutoff
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.PublicAggregates", "active_count": active,
				"removed_count": removed, "cutoff_at": cutoff,
			},
		})
	case "PersonalStatus":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "id query required")
			return
		}
		v := s.ledger.voters[id]
		if v == nil {
			errJSON(w, http.StatusNotFound, "not_found", "no such voter")
			return
		}
		kind, note := "participation", "registered"
		if !v.Valid {
			kind, note = "provisional", "soft-deleted"
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.PersonalViewAck", "kind": kind, "at": v.CreatedAt, "note": note,
			},
		})
	case "OfficialVoterRecord":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "id query required")
			return
		}
		v := s.ledger.voters[id]
		if v == nil {
			errJSON(w, http.StatusNotFound, "not_found", "no such voter")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.OfficialVoterRecord", "id": v.ID, "given_name": v.Given,
				"family_name": v.Family, "precinct_id": v.Precinct, "valid": v.Valid,
				"created_at": v.CreatedAt,
			},
		})
	case "PrecinctMirror":
		if precinct == "" {
			errJSON(w, http.StatusBadRequest, "missing_precinct", "precinct_id query required")
			return
		}
		src := s.ledger.voters
		cutoff := any(nil)
		if s.ledger.cutoff != "" {
			src = s.ledger.frozen
			cutoff = s.ledger.cutoff
		}
		voters := []map[string]any{}
		for _, v := range src {
			if v.Precinct != precinct {
				continue
			}
			voters = append(voters, map[string]any{
				"id": v.ID, "given_name": v.Given, "family_name": v.Family,
				"valid": v.Valid, "created_at": v.CreatedAt,
			})
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.PrecinctMirror", "precinct_id": precinct,
				"cutoff_at": cutoff, "voters": voters,
			},
		})
	default:
		errJSON(w, http.StatusNotFound, "unknown_query", "no handler for "+name)
	}
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8000", "host:port")
	flag.Parse()
	ln, err := net.Listen("tcp", *listen)
	if err != nil {
		panic(err)
	}
	fmt.Printf("READY %s\n", ln.Addr().String())
	srv := &http.Server{Handler: &server{ledger: newLedger()}}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
