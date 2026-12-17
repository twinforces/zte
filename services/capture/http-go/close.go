package main

func precinctCloseJSON(s *captureStore) map[string]any {
	checked := unique(s.checkIns)
	voidU := map[string]struct{}{}
	for _, v := range s.voids {
		u := str(v["printed_code"])
		if u != "" {
			voidU[u] = struct{}{}
		}
	}
	committed := []string{}
	seenU := map[string]struct{}{}
	for _, c := range s.commitments {
		wire, _ := c["wire"].(map[string]any)
		u := ""
		if wire != nil {
			u = str(wire["ballot_id"])
		}
		if u == "" {
			u = str(c["pair_id"])
		}
		if u == "" {
			continue
		}
		if _, ok := seenU[u]; ok {
			continue
		}
		seenU[u] = struct{}{}
		committed = append(committed, u)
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
	for _, u := range committed {
		if _, voided := voidU[u]; voided {
			continue
		}
		if pid := personForU[u]; pid != "" {
			successful[pid] = struct{}{}
		}
	}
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
	cast := len(committed)
	spoiled := len(voidU)
	stuff := len(s.duplicates)
	sheetAccounted := cast + spoiled + len(prov) + s.unused - stuff
	sheetRem := supplied - sheetAccounted
	return map[string]any{
		"@type": "ZTE.PrecinctClose",
		"people": map[string]any{
			"checked_in": peopleChecked, "successful_votes": succ,
			"walkaway": walkN, "void_unreplaced": voidN, "provisional_held": provN,
			"logged_nonvotes": logged, "remainder": peopleRem, "balanced": peopleRem == 0,
		},
		"sheets": map[string]any{
			"supplied": supplied, "cast_counted": cast, "spoiled_or_voided": spoiled,
			"provisional_held": len(prov), "unused": s.unused, "stuffing_extra": stuff,
			"remainder": sheetRem, "balanced": sheetRem == 0 && stuff == 0,
		},
	}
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
