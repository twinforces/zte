package main

import (
	"net/http"
	"strconv"
	"strings"
)

func cloneMaps(src map[string]map[string]any) map[string]map[string]any {
	out := map[string]map[string]any{}
	for k, v := range src {
		cp := map[string]any{}
		for ik, iv := range v {
			cp[ik] = iv
		}
		out[k] = cp
	}
	return out
}

func (s *server) submitElection(w http.ResponseWriter, body map[string]any, seat, actor, idem string) {
	if seat != "gov" {
		errJSON(w, http.StatusForbidden, "gov_required", "election definition needs the government seat")
		return
	}
	raw, _ := body["items"].([]any)
	if len(raw) == 0 {
		errJSON(w, http.StatusBadRequest, "missing_field", "body.items required")
		return
	}
	savedC := cloneMaps(s.ledger.contests)
	savedP := cloneMaps(s.ledger.parties)
	savedN := cloneMaps(s.ledger.nist)
	savedF := append([]map[string]any{}, s.ledger.facts...)
	fail := func(status int, code, msg string) {
		s.ledger.contests = savedC
		s.ledger.parties = savedP
		s.ledger.nist = savedN
		s.ledger.facts = savedF
		errJSON(w, status, code, msg)
	}
	extras := []map[string]any{}
	knownContests := map[string]bool{}
	knownParties := map[string]bool{}
	for id, c := range s.ledger.contests {
		if c["valid"] == true {
			knownContests[id] = true
		}
	}
	for _, p := range s.ledger.parties {
		if p["valid"] == true {
			knownParties[strings.ToLower(str(p["abbreviation"]))] = true
		}
	}
	type leaf struct {
		command string
		body    map[string]any
	}
	var items []leaf
	for i, it := range raw {
		item, ok := it.(map[string]any)
		if !ok {
			fail(http.StatusBadRequest, "bad_item", "items must be objects")
			return
		}
		cmd := str(item["command"])
		leafBody, _ := item["body"].(map[string]any)
		if leafBody == nil {
			leafBody = map[string]any{}
		}
		if cmd == "DefineContest" {
			cid := str(leafBody["id"])
			if cid == "" {
				cid = uuidv7()
			}
			leafBody["id"] = cid
			opts, _ := leafBody["options"].([]any)
			delete(leafBody, "options")
			delete(leafBody, "style_precincts")
			items = append(items, leaf{cmd, leafBody})
			for _, o := range opts {
				ob, ok := o.(map[string]any)
				if !ok {
					fail(http.StatusBadRequest, "bad_item", "options must be objects")
					return
				}
				ob["contest_id"] = cid
				items = append(items, leaf{"DefineOption", ob})
			}
			continue
		}
		if cmd == "" {
			fail(http.StatusBadRequest, "unknown_graph_command", "items["+strconv.Itoa(i)+"].command is not a definition leaf")
			return
		}
		items = append(items, leaf{cmd, leafBody})
	}
	for _, it := range items {
		switch it.command {
		case "DefineParty":
			name := str(it.body["name"])
			abbr := str(it.body["abbreviation"])
			if abbr == "" {
				abbr = str(it.body["Abbreviation"])
			}
			if name == "" {
				fail(http.StatusBadRequest, "missing_field", "body.name required")
				return
			}
			if abbr == "" {
				fail(http.StatusBadRequest, "missing_field", "body.abbreviation required")
				return
			}
			if knownParties[strings.ToLower(abbr)] {
				fail(http.StatusConflict, "duplicate_party", "abbreviation already in the catalog")
				return
			}
			pid := str(it.body["id"])
			if pid == "" {
				pid = uuidv7()
			}
			s.ledger.parties[pid] = map[string]any{"id": pid, "abbreviation": abbr, "name": name, "valid": true}
			knownParties[strings.ToLower(abbr)] = true
			extras = append(extras, map[string]any{"command": "DefineParty", "party_id": pid, "abbreviation": abbr})
		case "DefineContest":
			kind := str(it.body["kind"])
			if !contestKindOK(kind) {
				fail(http.StatusBadRequest, "bad_kind", "kind must be a NIST contest class ZTE serves")
				return
			}
			if kind == "candidate_office" && str(it.body["name"]) == "" {
				fail(http.StatusBadRequest, "missing_field", "body.name required")
				return
			}
			cid := str(it.body["id"])
			if cid == "" {
				cid = uuidv7()
			}
			s.ledger.contests[cid] = map[string]any{
				"id": cid, "name": str(it.body["name"]), "kind": kind, "valid": true,
				"options": []map[string]any{},
			}
			knownContests[cid] = true
			extras = append(extras, map[string]any{"command": "DefineContest", "contest_id": cid})
		case "DefineOption":
			cid := str(it.body["contest_id"])
			if cid == "" {
				fail(http.StatusBadRequest, "missing_field", "body.contest_id required")
				return
			}
			if !knownContests[cid] {
				fail(http.StatusBadRequest, "no_contest", "contest_id is not an accepted contest")
				return
			}
			seq, hasSeq := it.body["sequence"].([]any)
			writeIn, _ := it.body["write_in"].(bool)
			if writeIn {
				if hasSeq && len(seq) > 0 {
					fail(http.StatusBadRequest, "bad_sequence", "write-in sequence must be empty")
					return
				}
			} else if hasSeq && len(seq) > 0 && len(seq) < 2 {
				fail(http.StatusBadRequest, "bad_sequence", "body.sequence needs party and candidate slots when present")
				return
			}
			c := s.ledger.contests[cid]
			opts, _ := c["options"].([]map[string]any)
			oid := uuidv7()
			opt := map[string]any{"id": oid, "name": str(it.body["name"]), "contest_id": cid}
			opts = append(opts, opt)
			c["options"] = opts
			extras = append(extras, map[string]any{"command": "DefineOption", "option_id": oid})
		case "DefineReportingUnit":
			unitType := str(it.body["Type"])
			if unitType == "" {
				unitType = str(it.body["type"])
			}
			if !reportingUnitTypeOK(unitType) {
				fail(http.StatusBadRequest, "bad_kind", "Type must be an ElectionResults.ReportingUnitType")
				return
			}
			rid := uuidv7()
			s.ledger.nist[rid] = map[string]any{"id": rid, "kind": "reporting_unit", "valid": true, "Type": unitType}
			extras = append(extras, map[string]any{"command": "DefineReportingUnit", "id": rid})
		case "AssignStyleContest":
			cid := str(it.body["contest_id"])
			if !knownContests[cid] {
				fail(http.StatusBadRequest, "no_contest", "contest_id is not an accepted contest")
				return
			}
			extras = append(extras, map[string]any{"command": "AssignStyleContest", "contest_id": cid})
		default:
			fail(http.StatusBadRequest, "unknown_graph_command", it.command+" is not a definition leaf")
			return
		}
	}
	tx := uuidv7()
	out := map[string]any{
		"accepted": true, "status": "accepted", "ledger_tx_id": tx,
		"item_count": len(extras), "items": extras,
	}
	if idem != "" {
		s.ledger.idem[idem] = out
	}
	writeJSON(w, http.StatusOK, out)
}

