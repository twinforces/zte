package main

func sheetChannel(row map[string]any) string {
	ch := str(row["channel"])
	if ch == "" {
		return "precinct"
	}
	return ch
}

func livePrecinctU(s *captureStore, pid string) string {
	voidU := map[string]struct{}{}
	for _, v := range s.voids {
		u := str(v["printed_code"])
		if u != "" {
			voidU[u] = struct{}{}
		}
	}
	for _, row := range s.issued {
		if str(row["person_id"]) != pid || sheetChannel(row) != "precinct" {
			continue
		}
		u := str(row["printed_code"])
		if u == "" {
			continue
		}
		if _, voided := voidU[u]; !voided {
			return u
		}
	}
	return ""
}

func issuedRow(s *captureStore, printed string) map[string]any {
	for _, row := range s.issued {
		if str(row["printed_code"]) == printed {
			return row
		}
	}
	return nil
}

func mailInCount(s *captureStore, printed string) bool {
	for _, u := range s.mailCounted {
		if u == printed {
			return true
		}
	}
	for _, c := range s.commitments {
		wire, _ := c["wire"].(map[string]any)
		u := ""
		if wire != nil {
			u = str(wire["ballot_id"])
		}
		if u == "" {
			u = str(c["pair_id"])
		}
		if u == printed {
			return true
		}
	}
	return false
}

func precinctCloseJSON(s *captureStore) map[string]any {
	voidU := map[string]struct{}{}
	for _, v := range s.voids {
		u := str(v["printed_code"])
		if u != "" {
			voidU[u] = struct{}{}
		}
	}
	committed := []string{}
	seenU := map[string]struct{}{}
	addU := func(u string) {
		if u == "" {
			return
		}
		if _, ok := seenU[u]; ok {
			return
		}
		seenU[u] = struct{}{}
		committed = append(committed, u)
	}
	for _, c := range s.commitments {
		wire, _ := c["wire"].(map[string]any)
		u := ""
		if wire != nil {
			u = str(wire["ballot_id"])
		}
		if u == "" {
			u = str(c["pair_id"])
		}
		addU(u)
	}
	for _, u := range s.mailCounted {
		addU(u)
	}
	personForU := map[string]string{}
	for _, row := range s.issued {
		u := str(row["printed_code"])
		pid := str(row["person_id"])
		if u != "" && pid != "" {
			personForU[u] = pid
		}
	}
	successful := map[string]struct{}{}
	countedN := 0
	for _, u := range committed {
		if _, voided := voidU[u]; voided {
			continue
		}
		countedN++
		if pid := personForU[u]; pid != "" {
			successful[pid] = struct{}{}
		}
	}
	mailPeople := []string{}
	mailOutstanding := 0
	for _, row := range s.issued {
		if sheetChannel(row) != "mail" {
			continue
		}
		pid := str(row["person_id"])
		u := str(row["printed_code"])
		_, okSucc := successful[pid]
		_, inComm := seenU[u]
		_, voided := voidU[u]
		if pid != "" && (okSucc || inComm || voided) {
			mailPeople = append(mailPeople, pid)
		} else if u != "" && !voided {
			mailOutstanding++
		}
	}
	checked := unique(append(append([]string{}, s.checkIns...), mailPeople...))
	prov := map[string]struct{}{}
	for _, p := range s.provisionals {
		prov[p] = struct{}{}
	}
	voidPersons := map[string]struct{}{}
	for _, v := range s.voids {
		u := str(v["printed_code"])
		pid := personForU[u]
		if pid != "" {
			if _, ok := successful[pid]; !ok {
				voidPersons[pid] = struct{}{}
			}
		}
	}
	walk := map[string]struct{}{}
	for _, p := range s.walkaways {
		walk[p] = struct{}{}
	}
	walkN, voidN, provN := 0, 0, 0
	for _, p := range checked {
		if _, ok := successful[p]; ok {
			continue
		}
		if _, ok := prov[p]; ok {
			provN++
			continue
		}
		if _, ok := voidPersons[p]; ok {
			voidN++
			continue
		}
		if _, ok := walk[p]; ok {
			walkN++
		}
	}
	peopleChecked := len(checked)
	succ := len(successful)
	logged := walkN + voidN + provN
	peopleRem := peopleChecked - succ - logged
	supplied := len(s.issued)
	spoiled := len(voidU)
	stuff := len(s.duplicates)
	sheetAccounted := countedN + spoiled + len(prov) + s.unused + mailOutstanding - stuff
	sheetRem := supplied - sheetAccounted
	gid := "precinct"
	return map[string]any{
		"@type": "ZTE.PrecinctClose",
		"BallotCounts": []map[string]any{
			{"@type": "ElectionResults.BallotCounts", "GpUnitId": gid, "Type": "total", "BallotsCast": countedN},
			{"@type": "ElectionResults.BallotCounts", "GpUnitId": gid, "Type": "election-day", "BallotsCast": succ},
			{"@type": "ElectionResults.BallotCounts", "GpUnitId": gid, "Type": "absentee-mail", "BallotsOutstanding": mailOutstanding},
			{"@type": "ElectionResults.BallotCounts", "GpUnitId": gid, "Type": "provisional", "BallotsCast": provN},
		},
		"people": map[string]any{
			"checked_in": peopleChecked, "successful_votes": succ,
			"walkaway": walkN, "void_unreplaced": voidN, "provisional_held": provN,
			"logged_nonvotes": logged, "remainder": peopleRem, "balanced": peopleRem == 0,
		},
		"sheets": map[string]any{
			"supplied": supplied, "cast_counted": countedN, "spoiled_or_voided": spoiled,
			"provisional_held": len(prov), "unused": s.unused, "mail_outstanding": mailOutstanding,
			"stuffing_extra": stuff, "remainder": sheetRem, "balanced": sheetRem == 0 && stuff == 0,
		},
	}
}

func reconcileAbsentee(s *captureStore, pid, mailU, precinctU string) (map[string]any, string, string, int) {
	mailRow := issuedRow(s, mailU)
	precRow := issuedRow(s, precinctU)
	if mailRow == nil || sheetChannel(mailRow) != "mail" {
		return nil, "unknown_mail", "RecordMailReceived first", 404
	}
	if str(mailRow["person_id"]) != pid {
		return nil, "person_mismatch", "mail U is another person", 409
	}
	if precRow == nil || sheetChannel(precRow) != "precinct" {
		return nil, "unknown_precinct", "RecordBallotIssued first", 404
	}
	if str(precRow["person_id"]) != pid {
		return nil, "person_mismatch", "precinct U is another person", 409
	}
	if mailU == precinctU {
		return nil, "same_u", "mail and precinct U must differ", 409
	}
	for _, r := range s.reconciliations {
		if str(r["person_id"]) == pid && str(r["mail_u"]) == mailU && str(r["precinct_u"]) == precinctU {
			return r, "", "", 200
		}
	}
	rec := map[string]any{
		"@type": "ZTE.AbsenteeReconciliation", "person_id": pid,
		"mail_u": mailU, "precinct_u": precinctU,
		"night_included": mailInCount(s, mailU), "superseded_at": utcNow(),
	}
	s.reconciliations = append(s.reconciliations, rec)
	foundVoid := false
	for _, v := range s.voids {
		if str(v["printed_code"]) == mailU {
			foundVoid = true
			break
		}
	}
	if !foundVoid {
		s.voids = append(s.voids, map[string]any{
			"@type": "ZTE.SheetVoid", "printed_code": mailU,
			"reason": "absentee_superseded", "voided_at": rec["superseded_at"],
		})
	}
	return rec, "", "", 200
}

func unique(in []string) []string {
	seen := map[string]struct{}{}
	out := []string{}
	for _, x := range in {
		if _, ok := seen[x]; ok {
			continue
		}
		seen[x] = struct{}{}
		out = append(out, x)
	}
	return out
}

func str(v any) string {
	if v == nil {
		return ""
	}
	s, _ := v.(string)
	return s
}
