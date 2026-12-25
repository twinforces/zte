package main

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"sort"
	"strings"
)

func asString(v any, fallback string) string {
	switch t := v.(type) {
	case nil:
		return fallback
	case string:
		s := strings.TrimSpace(t)
		if s == "" {
			return fallback
		}
		return s
	case float64:
		if t == float64(int64(t)) {
			return fmt.Sprintf("%d", int64(t))
		}
		return strings.TrimRight(strings.TrimRight(fmt.Sprintf("%f", t), "0"), ".")
	default:
		s := strings.TrimSpace(fmt.Sprint(v))
		if s == "" || s == "<nil>" {
			return fallback
		}
		return s
	}
}

func stampInventory(commit map[string]any, body map[string]any) {
	commit["container_id"] = asString(body["container_id"], "unboxed")
	commit["device_id"] = asString(body["device_id"], "lab-hopper")
	commit["scan_pass"] = asString(body["scan_pass"], "1")
}

func printedCodeOf(commit map[string]any) string {
	if wire, ok := commit["wire"].(map[string]any); ok {
		if u := asString(wire["ballot_id"], ""); u != "" {
			return u
		}
	}
	return asString(commit["pair_id"], "")
}

func cardInventoryJSON(commits []map[string]any, container string) map[string]any {
	type key struct{ tote, device, pass string }
	grouped := map[key]map[string]any{}
	order := []key{}
	for _, c := range commits {
		tote := asString(c["container_id"], "unboxed")
		if container != "" && tote != container {
			continue
		}
		k := key{tote, asString(c["device_id"], "lab-hopper"), asString(c["scan_pass"], "1")}
		box, ok := grouped[k]
		if !ok {
			box = map[string]any{
				"@type": "ZTE.CardBox", "container_id": k.tote, "device_id": k.device,
				"scan_pass": k.pass, "sheet_count": 0, "printed_codes": []string{}, "pair_ids": []string{},
			}
			grouped[k] = box
			order = append(order, k)
		}
		box["sheet_count"] = box["sheet_count"].(int) + 1
		u := printedCodeOf(c)
		pair := asString(c["pair_id"], u)
		codes := box["printed_codes"].([]string)
		if u != "" && !contains(codes, u) {
			box["printed_codes"] = append(codes, u)
		}
		pairs := box["pair_ids"].([]string)
		if pair != "" && !contains(pairs, pair) {
			box["pair_ids"] = append(pairs, pair)
		}
	}
	sort.Slice(order, func(i, j int) bool {
		a, b := order[i], order[j]
		if a.tote != b.tote {
			return a.tote < b.tote
		}
		if a.device != b.device {
			return a.device < b.device
		}
		return a.pass < b.pass
	})
	boxes := []map[string]any{}
	total := 0
	for _, k := range order {
		boxes = append(boxes, grouped[k])
		total += grouped[k]["sheet_count"].(int)
	}
	return map[string]any{
		"@type": "ZTE.CardInventory", "boxes": boxes, "sheet_count": total, "box_count": len(boxes),
	}
}

func marksList(v any) []map[string]any {
	raw, _ := v.([]any)
	out := []map[string]any{}
	for _, item := range raw {
		m, _ := item.(map[string]any)
		if m == nil {
			continue
		}
		oid := asString(m["option_id"], "")
		st := asString(m["state"], "")
		if oid == "" || (st != "mark" && st != "no_mark") {
			continue
		}
		out = append(out, map[string]any{"option_id": oid, "state": st})
	}
	return out
}

func marksFP(marks []map[string]any) string {
	parts := []string{}
	for _, m := range marks {
		parts = append(parts, asString(m["option_id"], "")+"="+asString(m["state"], ""))
	}
	sort.Strings(parts)
	return strings.Join(parts, ",")
}

func changedBits(original, current []map[string]any) []map[string]any {
	orig := map[string]string{}
	for _, m := range original {
		orig[asString(m["option_id"], "")] = asString(m["state"], "")
	}
	out := []map[string]any{}
	for _, m := range current {
		oid := asString(m["option_id"], "")
		st := asString(m["state"], "")
		prev := orig[oid]
		if oid != "" && prev != "" && prev != st {
			out = append(out, map[string]any{"option_id": oid, "from": prev, "to": st})
		}
	}
	return out
}

func originalMarksFromWire(wire map[string]any) []map[string]any {
	if wire == nil {
		return []map[string]any{}
	}
	return marksList(wire["marks"])
}

func ensureReview(st *captureStore, printed string, wire map[string]any, png []byte, book map[string]any, voteFor map[string]int, threshold float64) {
	if printed == "" {
		return
	}
	if st.reviews == nil {
		st.reviews = map[string]map[string]any{}
	}
	if _, ok := st.reviews[printed]; ok {
		return
	}
	if threshold <= 0 {
		threshold = 0.10
	}
	st.reviews[printed] = map[string]any{
		"@type": "ZTE.BallotReview", "printed_code": printed,
		"original_marks": originalMarksFromWire(wire),
		"options": optionRows(book),
		"fills": optionFills(png, book),
		"mark_fill_threshold": threshold,
		"vote_for": voteForMap(book, voteFor),
		"vote_variation": voteVariationMap(book),
		"interpretations": []map[string]any{}, "contacts": []map[string]any{},
		"status": "open", "changed_bits": []map[string]any{}, "disagreement": nil,
	}
}

func applyInterpretation(review map[string]any, actor, party string, marks []map[string]any, at string) (string, string) {
	if actor == "" {
		return "missing_actor", "meta.actor_key_id required"
	}
	if party == "" {
		return "missing_party", "body.party_id required (reviewer affiliation)"
	}
	if len(marks) == 0 {
		return "missing_marks", "body.marks is the reviewer's occupancy"
	}
	orig, _ := review["original_marks"].([]map[string]any)
	row := map[string]any{
		"actor_key_id": actor, "party_id": party, "marks": marks, "recorded_at": at,
		"changed_bits": changedBits(orig, marks),
	}
	prior, _ := review["interpretations"].([]map[string]any)
	others := []map[string]any{}
	for _, r := range prior {
		if asString(r["actor_key_id"], "") != actor {
			others = append(others, r)
		}
	}
	proposed := append(others, row)
	parties := map[string]struct{}{}
	for _, r := range proposed {
		parties[asString(r["party_id"], "")] = struct{}{}
	}
	if len(proposed) >= 2 && len(parties) < 2 {
		return "same_party", "two-party boards need different party_id"
	}
	review["interpretations"] = proposed
	if len(proposed) < 2 {
		review["status"] = "open"
		review["changed_bits"] = changedBits(orig, marks)
		review["disagreement"] = nil
		return "", ""
	}
	fps := map[string]struct{}{}
	for _, r := range proposed {
		mm, _ := r["marks"].([]map[string]any)
		fps[marksFP(mm)] = struct{}{}
	}
	if len(fps) == 1 {
		review["status"] = "agreed"
		first, _ := proposed[0]["marks"].([]map[string]any)
		review["changed_bits"] = changedBits(orig, first)
		review["disagreement"] = nil
		return "", ""
	}
	ids := []string{}
	ps := []string{}
	for _, r := range proposed {
		ids = append(ids, asString(r["actor_key_id"], ""))
		ps = append(ps, asString(r["party_id"], ""))
	}
	review["status"] = "disagreed"
	review["changed_bits"] = []map[string]any{}
	review["disagreement"] = map[string]any{
		"@type": "ZTE.AdjudicationDisagreement", "printed_code": review["printed_code"],
		"actor_ids": ids, "party_ids": ps,
		"summary": "two-party occupancy split; no silent majority; paper stays",
		"detected_at": at,
	}
	return "", ""
}

func adjudicationEntry(review map[string]any) map[string]any {
	orig, _ := review["original_marks"].([]map[string]any)
	if orig == nil {
		orig = []map[string]any{}
	}
	readers := []map[string]any{}
	for _, r := range review["interpretations"].([]map[string]any) {
		mm, _ := r["marks"].([]map[string]any)
		bits, _ := r["changed_bits"].([]map[string]any)
		if bits == nil {
			bits = changedBits(orig, mm)
		}
		readers = append(readers, map[string]any{
			"actor_key_id": r["actor_key_id"], "party_id": r["party_id"],
			"marks": mm, "changed_bits": bits, "recorded_at": r["recorded_at"],
		})
	}
	bits, _ := review["changed_bits"].([]map[string]any)
	if bits == nil {
		bits = []map[string]any{}
	}
	return map[string]any{
		"@type": "ZTE.AdjudicationLogEntry", "printed_code": review["printed_code"],
		"original_marks": orig, "interpretations": readers, "changed_bits": bits,
		"status": asString(review["status"], "open"), "disagreement": review["disagreement"],
	}
}

func adjudicationLogJSON(reviews map[string]map[string]any, printed string) map[string]any {
	keys := []string{}
	for k := range reviews {
		if printed != "" && k != printed {
			continue
		}
		keys = append(keys, k)
	}
	sort.Strings(keys)
	entries := []map[string]any{}
	for _, k := range keys {
		rec := reviews[k]
		inter, _ := rec["interpretations"].([]map[string]any)
		if len(inter) == 0 {
			continue
		}
		entries = append(entries, adjudicationEntry(rec))
	}
	return map[string]any{
		"@type": "ZTE.AdjudicationLog", "entries": entries, "sheet_count": len(entries),
	}
}

func wireSHA(wire map[string]any) string {
	if wire == nil {
		wire = map[string]any{}
	}
	bid := asString(wire["ballot_id"], asString(wire["id"], ""))
	parts := []string{}
	for _, m := range marksList(wire["marks"]) {
		parts = append(parts, asString(m["option_id"], "")+"="+asString(m["state"], ""))
	}
	sort.Strings(parts)
	sum := sha256.Sum256([]byte(bid + "|" + strings.Join(parts, ",")))
	return hex.EncodeToString(sum[:])
}

func logicAndAccuracyJSON(commits []map[string]any) map[string]any {
	sheets := []map[string]any{}
	zero := true
	h := sha256.New()
	for _, commit := range commits {
		wire, _ := commit["wire"].(map[string]any)
		sha := wireSHA(wire)
		raw, _ := hex.DecodeString(sha)
		h.Write(raw)
		var marks any
		if wire != nil {
			marks = wire["marks"]
		}
		for _, m := range marksList(marks) {
			if asString(m["state"], "") == "mark" {
				zero = false
			}
		}
		sheets = append(sheets, map[string]any{
			"printed_code": printedCodeOf(commit), "wire_sha256": sha,
		})
	}
	kind := "zero"
	if len(sheets) > 0 && !zero {
		kind = "test_deck"
	}
	if len(sheets) == 0 {
		zero = true
	}
	return map[string]any{
		"@type": "ZTE.LogicAndAccuracyReport", "kind": kind, "zero": zero,
		"sheet_count": len(sheets), "report_sha256": hex.EncodeToString(h.Sum(nil)),
		"sheets": sheets,
	}
}
