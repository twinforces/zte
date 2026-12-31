package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"

	timer "zte-timer"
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
		"EnrollHardwareKey": true, "RevokeHardwareKey": true, "CompensateCommand": true, "DefineContest": true, "DefineOption": true, "DefineParty": true, "DefineReportingUnit": true, "SubmitElectionDefinition": true, "RecordElectionEvent": true, "IssueBallotSheet": true,
		"LoadCanaryEnvelope": true, "NoteImageCommitment": true,
	}
	if needsSeat[name] && seat == "" {
		errJSON(w, http.StatusUnauthorized, "unknown_actor", "actor_key_id is not an enrolled seat")
		return
	}
	if seat != "" {
		if roleRefused(s.ledger.roleFor(actor), name) {
			errJSON(w, http.StatusForbidden, "unauthorized_role", "role cannot issue "+name)
			return
		}
		if !commandGranted(s.ledger.keys[actor].asMap(actor), name) {
			errJSON(w, http.StatusForbidden, "command_not_granted", "vouch does not grant "+name)
			return
		}
	}
	switch name {
	case "RegisterVoter":
		for _, f := range []string{"given_name", "family_name", "precinct_id"} {
			if str(env.Body[f]) == "" {
				errJSON(w, http.StatusBadRequest, "missing_field", "body."+f+" required")
				return
			}
		}
		if !s.ledger.inScope(actor, str(env.Body["precinct_id"])) {
			errJSON(w, http.StatusForbidden, "out_of_scope", "this key is not enrolled for that precinct")
			return
		}
		writeJSON(w, http.StatusOK, s.ledger.propose(name, env.Body, seat, actor, idem, false))
	case "SoftDeleteVoter":
		if str(env.Body["record_id"]) == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.record_id required")
			return
		}
		if v := s.ledger.voters[str(env.Body["record_id"])]; v != nil && !s.ledger.inScope(actor, v.Precinct) {
			errJSON(w, http.StatusForbidden, "out_of_scope", "this key is not enrolled for that precinct")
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
	case "EnrollHardwareKey":
		vouched, verr := checkVouch(s.ledger.keys[actor].asMap(actor), env.Body)
		if verr != nil {
			status := http.StatusForbidden
			if verr.Code == "unknown_actor" {
				status = http.StatusUnauthorized
			}
			if verr.Code == "missing_field" {
				status = http.StatusBadRequest
			}
			errJSON(w, status, verr.Code, verr.Message)
			return
		}
		kid := vouched.KeyID
		if _, ok := s.ledger.keys[kid]; ok {
			errJSON(w, http.StatusConflict, "duplicate_key", "key_id already enrolled or revoked")
			return
		}
		target := str(env.Body["seat_id"])
		if target == "" {
			target = seat
		}
		if target != seat && seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "mapping a card onto another seat needs the government seat")
			return
		}
		s.ledger.keys[kid] = &hwKey{
			Seat:        target,
			Valid:       true,
			Scope:       vouched.Scope,
			Email:       vouched.Email,
			Role:        vouched.Role,
			VouchedBy:   vouched.VouchedBy,
			MayEnroll:   joinNamesPtr(vouched.MayEnroll, vouched.MayEnrollSet),
			MayCommands: joinNamesPtr(vouched.MayCommands, vouched.MayCommandsSet),
		}
		tx := uuidv7()
		out := map[string]any{
			"accepted": true, "ledger_tx_id": tx, "key_id": kid, "seat_id": target,
			"email": vouched.Email, "role": vouched.Role, "precinct_scope": vouched.Scope,
			"vouched_by": vouched.VouchedBy,
			"may_enroll": joinNames(vouched.MayEnroll, vouched.MayEnrollSet),
			"may_commands": joinNames(vouched.MayCommands, vouched.MayCommandsSet),
		}
		if idem != "" {
			s.ledger.idem[idem] = out
		}
		writeJSON(w, http.StatusOK, out)
	case "RevokeHardwareKey":
		kid := str(env.Body["key_id"])
		reason := str(env.Body["reason"])
		if kid == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.key_id required")
			return
		}
		if reason == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.reason required")
			return
		}
		k := s.ledger.keys[kid]
		if k == nil {
			errJSON(w, http.StatusNotFound, "unknown_key", "key_id is not enrolled")
			return
		}
		actorRow := s.ledger.keys[actor].asMap(actor)
		if !isGovRoot(actorRow) && k.VouchedBy != actor {
			if actorRow == nil || str(actorRow["seat_id"]) != "gov" {
				errJSON(w, http.StatusForbidden, "not_your_vouch", "only the voucher or government may revoke this key")
				return
			}
		}
		last := k.Valid && s.ledger.liveCount(k.Seat) == 1
		already := !k.Valid
		k.Valid = false
		s.ledger.revoked.remember(kid)
		tx := uuidv7()
		out := map[string]any{
			"accepted": true, "ledger_tx_id": tx, "key_id": kid,
			"last_key_for_seat": last, "already": already,
		}
		if idem != "" {
			s.ledger.idem[idem] = out
		}
		writeJSON(w, http.StatusOK, out)
	case "CompensateCommand":
		if seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "CompensateCommand needs the government seat")
			return
		}
		tid := str(env.Body["target_id"])
		reason := str(env.Body["reason"])
		if tid == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.target_id required")
			return
		}
		if reason == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.reason required")
			return
		}
		v := s.ledger.voters[tid]
		if v == nil {
			errJSON(w, http.StatusNotFound, "not_found", "target_id is not a voter record")
			return
		}
		already := !v.Valid
		v.Valid = false
		cid := uuidv7()
		comp := map[string]any{
			"@type": "ZTE.Compensation", "id": cid, "target_id": tid, "target_kind": "voter",
			"reason": reason, "actor_key_id": actor, "precinct_id": v.Precinct, "already": already,
		}
		s.ledger.compensations = append(s.ledger.compensations, comp)
		out := map[string]any{
			"accepted": true, "status": "accepted", "ledger_tx_id": cid,
			"compensation_id": cid, "target_id": tid, "already": already,
		}
		if idem != "" {
			s.ledger.idem[idem] = out
		}
		writeJSON(w, http.StatusOK, out)
	case "BeginPasskeyChallenge":
		ch := uuidv7()
		s.ledger.challenges[ch] = true
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "challenge": ch, "placeholder": true})
	case "DefineContest":
		if seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "election definition needs the government seat")
			return
		}
		kind := str(env.Body["kind"])
		if !contestKindOK(kind) {
			errJSON(w, http.StatusBadRequest, "bad_kind", "kind must be a NIST contest class ZTE serves")
			return
		}
		if kind == "candidate_office" && str(env.Body["name"]) == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.name required")
			return
		}
		cid := uuidv7()
		s.ledger.contests[cid] = map[string]any{"id": cid, "name": str(env.Body["name"]), "kind": kind, "valid": true}
		s.ledger.note("ZTE.DefineContest", actor, map[string]any{"id": cid, "contest_id": cid, "name": str(env.Body["name"]), "kind": kind})
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "ledger_tx_id": cid, "contest_id": cid})
	case "DefineParty":
		if seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "election definition needs the government seat")
			return
		}
		name := str(env.Body["name"])
		abbr := str(env.Body["abbreviation"])
		if abbr == "" {
			abbr = str(env.Body["Abbreviation"])
		}
		if name == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.name required")
			return
		}
		if abbr == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.abbreviation required")
			return
		}
		for _, p := range s.ledger.parties {
			if strings.EqualFold(str(p["abbreviation"]), abbr) && p["valid"] == true {
				errJSON(w, http.StatusConflict, "duplicate_party", "abbreviation already in the catalog")
				return
			}
		}
		pid := uuidv7()
		s.ledger.parties[pid] = map[string]any{"id": pid, "abbreviation": abbr, "name": name, "valid": true}
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "ledger_tx_id": pid, "party_id": pid, "abbreviation": abbr, "name": name})
	case "DefineReportingUnit":
		if seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "election definition needs the government seat")
			return
		}
		unitType := str(env.Body["Type"])
		if unitType == "" {
			unitType = str(env.Body["type"])
		}
		if !reportingUnitTypeOK(unitType) {
			errJSON(w, http.StatusBadRequest, "bad_kind", "Type must be an ElectionResults.ReportingUnitType")
			return
		}
		unitName := str(env.Body["name"])
		if unitName == "" {
			unitName = str(env.Body["Name"])
		}
		if unitName == "" {
			unitName = str(env.Body["Number"])
		}
		if unitName == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.name or Number required")
			return
		}
		rid := uuidv7()
		doc := map[string]any{"id": rid, "kind": "reporting_unit", "valid": true, "@type": "ElectionResults.ReportingUnit", "Type": unitType, "Name": unitName}
		s.ledger.nist[rid] = doc
		s.ledger.note("ZTE.DefineReportingUnit", actor, doc)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "ledger_tx_id": rid, "id": rid, "kind": "reporting_unit"})
	case "RecordElectionEvent":
		evType := str(env.Body["Type"])
		if evType == "" {
			evType = str(env.Body["type"])
		}
		if evType == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.Type required")
			return
		}
		eid := uuidv7()
		doc := map[string]any{"id": eid, "kind": "election_event", "valid": true, "@type": "EventLogging.Event", "Id": eid, "Type": evType, "Disposition": "success"}
		if d := str(env.Body["Description"]); d != "" {
			doc["Description"] = d
		}
		s.ledger.nist[eid] = doc
		s.ledger.note("ZTE.RecordElectionEvent", actor, doc)
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "ledger_tx_id": eid, "id": eid, "event_id": eid, "kind": "election_event"})
	case "IssueBallotSheet":
		if seat != "gov" {
			errJSON(w, http.StatusForbidden, "gov_required", "election definition needs the government seat")
			return
		}
		pid := str(env.Body["precinct_id"])
		if pid == "" {
			pid = "official-preview"
		}
		if !s.ledger.inScope(actor, pid) {
			errJSON(w, http.StatusForbidden, "out_of_scope", "this key is not enrolled for that precinct")
			return
		}
		code := uuidv7()
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "status": "accepted", "ledger_tx_id": code, "printed_code": code})
	case "LoadCanaryEnvelope":
		s.loadCanary(w, env.Body, idem)
	case "RecordCanaryClaim":
		s.claimCanary(w, env.Body, idem)
	case "SubmitElectionDefinition":
		s.submitElection(w, env.Body, seat, actor, idem)
	case "NoteImageCommitment":
		printed := str(env.Body["printed_code"])
		if printed == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "body.printed_code required")
			return
		}
		s.ledger.committedU[printed] = true
		tx := uuidv7()
		writeJSON(w, http.StatusOK, map[string]any{"accepted": true, "ledger_tx_id": tx, "printed_code": printed})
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
	case "ProofingReports":
		if actor == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.ProofingReports", "report_count": 0, "reports": []map[string]any{},
			},
		})
	case "SystemIdentification":
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": map[string]any{
				"@type": "ZTE.SystemIdentification",
				"product": "ZTE", "product_name": "Zero-Trust Election",
				"service": "registration", "runtime": "go",
				"ledger": "memory", "fabric_version": nil,
				"counters": occupancyCounters(),
				"style_hashes": []map[string]any{},
			},
		})
	case "SignedHashValidation":
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  signedHashBody(),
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
	case "HardwareKey":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "query id is the key_id")
			return
		}
		k := s.ledger.keys[id]
		if k == nil {
			errJSON(w, http.StatusNotFound, "unknown_key", id)
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  k.queryMap(id),
		})
	case "ListHardwareKeys":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		rows := []map[string]any{}
		for id, k := range s.ledger.keys {
			rows = append(rows, k.asMap(id))
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.HardwareKeyList", "keys": rows}})
	case "Compensation":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		if id != "" {
			for _, c := range s.ledger.compensations {
				if str(c["id"]) == id {
					writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": c})
					return
				}
			}
			errJSON(w, http.StatusNotFound, "not_found", "no such compensation")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  map[string]any{"@type": "ZTE.CompensationList", "compensations": s.ledger.compensations},
		})
	case "RecordHistory":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "id query is the record id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body":  map[string]any{"@type": "ZTE.RecordHistory", "id": id, "lines": s.ledger.history(id)},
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
		rec := map[string]any{
			"@type": "ZTE.OfficialVoterRecord", "id": v.ID, "given_name": v.Given,
			"family_name": v.Family, "precinct_id": v.Precinct, "valid": v.Valid,
			"created_at": v.CreatedAt,
		}
		for k, val := range v.Extra {
			if k == "@type" {
				continue
			}
			if _, ok := rec[k]; !ok {
				rec[k] = val
			}
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"as_of": asOf,
			"body": rec,
		})
	case "CommandMatrix":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": matrixQueryBody()})
	case "ListPendingProposals":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		items := []map[string]any{}
		m, n := policyMN()
		for _, p := range s.ledger.proposals {
			if p.Status != "pending" {
				continue
			}
			seats := []string{}
			for seat := range p.Sigs {
				seats = append(seats, seat)
			}
			items = append(items, map[string]any{
				"id": p.ID, "command_name": p.Command, "status": p.Status,
				"signatures": len(p.Sigs), "signed_seat_ids": seats, "m": m, "n": n,
			})
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.PendingProposalList", "proposals": items}})
	case "ListContests":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		rows := []map[string]any{}
		for _, c := range s.ledger.contests {
			rows = append(rows, c)
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.ContestList", "contests": rows}})
	case "ListParties":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		prows := []map[string]any{}
		for _, p := range s.ledger.parties {
			prows = append(prows, p)
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.PartyList", "parties": prows}})
	case "ListReportingUnits":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		items := []map[string]any{}
		for _, n := range s.ledger.nist {
			if str(n["kind"]) == "reporting_unit" {
				items = append(items, n)
			}
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.ListReportingUnits", "items": items}})
	case "ElectionEventLog":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		events := []map[string]any{}
		for _, n := range s.ledger.nist {
			if str(n["kind"]) == "election_event" {
				events = append(events, n)
			}
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "EventLogging.ElectionEventLog", "events": events}})
	case "NextPrintedCode":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "ZTE.PrintedCode", "printed_code": uuidv7(), "uuid_version": 4}})
	case "Eligibility":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "VRI.VoterRecordsResponse", "id": id}})
	case "Aliveness":
		if s.ledger.seatFor(actor) == "" {
			errJSON(w, http.StatusUnauthorized, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{"@type": "VRI.VoterRecordsResponse", "alive": true}})
	case "CanaryEnvelopeStatus":
		hour := strings.TrimSpace(r.URL.Query().Get("hour_window_start"))
		if precinct == "" || hour == "" {
			errJSON(w, http.StatusBadRequest, "missing_field", "precinct_id and hour_window_start required")
			return
		}
		env := s.ledger.envelopes[precinct+"|"+hour]
		if env == nil {
			errJSON(w, http.StatusNotFound, "not_found", "no envelope this hour")
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{
			"@type": "ZTE.CanaryEnvelopeStatus", "precinct_id": precinct, "hour_window_start": hour,
			"stuffed": env.stuffed, "remaining": env.remaining, "claimed": env.stuffed - env.remaining,
		}})
	case "CanaryPage":
		if id == "" {
			errJSON(w, http.StatusBadRequest, "missing_id", "id is checksum_id")
			return
		}
		for _, c := range s.ledger.claims {
			if str(c["checksum_id"]) == id && str(c["revealed_at"]) != "" {
				writeJSON(w, http.StatusOK, map[string]any{"as_of": asOf, "body": map[string]any{
					"@type": "ZTE.CanaryPage", "checksum_id": id, "revealed_at": c["revealed_at"],
				}})
				return
			}
		}
		errJSON(w, http.StatusNotFound, "not_found", "no public canary page")
		return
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

func contestKindOK(kind string) bool {
	switch kind {
	case "candidate_office", "initiative", "proposition", "retention", "party", "straight_party", "party_preference", "activation":
		return true
	}
	return false
}

func reportingUnitTypeOK(t string) bool {
	switch t {
	case "ballot-batch", "ballot-style-area", "borough", "city", "city-council", "combined-precinct",
		"congressional", "country", "county", "county-council", "drop-box", "judicial", "municipality",
		"other", "polling-place", "precinct", "school", "special", "split-precinct", "state", "state-house",
		"state-senate", "town", "township", "utility", "village", "vote-center", "ward", "water":
		return true
	}
	return false
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8000", "host:port")
	flag.Parse()
	ln, err := net.Listen("tcp", *listen)
	if err != nil {
		panic(err)
	}
	fmt.Printf("READY %s\n", ln.Addr().String())
	srv := &http.Server{Handler: timer.Wrap(timer.NewRegistry(), &server{ledger: newLedger()})}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
