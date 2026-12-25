package main

import (
	"math"
	"sort"
)

var stationClassOrder = []string{"overvote", "undervote", "unreadable", "non-vote"}

type optFill struct {
	oid  string
	fill float64
}

func isMarginal(fill, threshold, band float64) bool {
	if fill <= 0 || fill >= 1 {
		return false
	}
	return math.Abs(fill-threshold) <= band
}

func tieEpsilon(threshold float64) float64 {
	return 0.5 * threshold
}

func interpretContest(fills []optFill, voteFor int, threshold float64) map[string]string {
	eps := tieEpsilon(threshold)
	states := map[string]string{}
	for _, p := range fills {
		states[p.oid] = "no_mark"
	}
	above := []optFill{}
	for _, p := range fills {
		if p.fill >= threshold {
			above = append(above, p)
		}
	}
	if len(above) == 0 {
		return states
	}
	if voteFor != 1 {
		for _, p := range above {
			states[p.oid] = "mark"
		}
		return states
	}
	sort.SliceStable(above, func(i, j int) bool {
		return above[i].fill > above[j].fill
	})
	top := above[0]
	tied := []string{}
	for _, p := range above {
		if top.fill-p.fill < eps {
			tied = append(tied, p.oid)
		}
	}
	if len(tied) > 1 {
		for _, oid := range tied {
			states[oid] = "mark"
		}
		return states
	}
	states[top.oid] = "mark"
	return states
}

func asFillMap(v any) map[string]float64 {
	out := map[string]float64{}
	switch t := v.(type) {
	case map[string]float64:
		return t
	case map[string]any:
		for k, n := range t {
			out[k] = asFloat(n, 0)
		}
	}
	return out
}

func asOptList(v any) []map[string]any {
	switch t := v.(type) {
	case []map[string]any:
		return t
	case []any:
		out := []map[string]any{}
		for _, x := range t {
			if m, ok := x.(map[string]any); ok {
				out = append(out, m)
			}
		}
		return out
	}
	return nil
}

func asIntMap(v any) map[string]int {
	out := map[string]int{}
	switch t := v.(type) {
	case map[string]int:
		return t
	case map[string]any:
		for k, n := range t {
			out[k] = fillInt(n)
		}
	}
	return out
}

func asStrMap(v any) map[string]string {
	out := map[string]string{}
	switch t := v.(type) {
	case map[string]string:
		return t
	case map[string]any:
		for k, n := range t {
			out[k] = asString(n, "")
		}
	}
	return out
}

func classifyContests(fills map[string]float64, options []map[string]any, voteFor map[string]int, threshold, band float64, voteVariation map[string]string) []map[string]any {
	byContest := map[string][]string{}
	order := []string{}
	seenCID := map[string]struct{}{}
	for _, opt := range options {
		oid := asString(opt["option_id"], "")
		if oid == "" {
			continue
		}
		cid := asString(opt["contest_id"], "")
		if cid == "" {
			cid = "_"
		}
		if _, ok := seenCID[cid]; !ok {
			seenCID[cid] = struct{}{}
			order = append(order, cid)
		}
		dup := false
		for _, existing := range byContest[cid] {
			if existing == oid {
				dup = true
				break
			}
		}
		if !dup {
			byContest[cid] = append(byContest[cid], oid)
		}
	}
	for oid := range fills {
		found := false
		for _, oids := range byContest {
			for _, x := range oids {
				if x == oid {
					found = true
					break
				}
			}
			if found {
				break
			}
		}
		if found {
			continue
		}
		if _, ok := seenCID["_"]; !ok {
			seenCID["_"] = struct{}{}
			order = append(order, "_")
		}
		byContest["_"] = append(byContest["_"], oid)
	}
	sort.Strings(order)
	contests := []map[string]any{}
	for _, cid := range order {
		oids := byContest[cid]
		n := 1
		if voteFor != nil {
			if v, ok := voteFor[cid]; ok && v != 0 {
				n = v
			}
		}
		pairs := make([]optFill, 0, len(oids))
		for _, oid := range oids {
			pairs = append(pairs, optFill{oid: oid, fill: fills[oid]})
		}
		ranked := voteVariation != nil && voteVariation[cid] == "rcv"
		var states map[string]string
		if ranked {
			states = map[string]string{}
			for _, p := range pairs {
				states[p.oid] = "no_mark"
			}
		} else {
			states = interpretContest(pairs, n, threshold)
		}
		nMark := 0
		for _, st := range states {
			if st == "mark" {
				nMark++
			}
		}
		unread := ranked
		for _, p := range pairs {
			if isMarginal(p.fill, threshold, band) {
				unread = true
				break
			}
		}
		contestClass := "ok"
		if unread {
			contestClass = "unreadable"
		} else if nMark > n {
			contestClass = "overvote"
		} else if nMark < n {
			contestClass = "undervote"
		}
		ovals := []map[string]any{}
		for _, p := range pairs {
			ovalClass := "empty"
			if ranked || isMarginal(p.fill, threshold, band) {
				ovalClass = "unreadable"
			} else if states[p.oid] == "mark" {
				if contestClass == "overvote" {
					ovalClass = "overvote"
				} else {
					ovalClass = "vote"
				}
			} else if p.fill >= threshold {
				ovalClass = "non-vote"
			} else if p.fill > 0 {
				ovalClass = "undervote"
			}
			var contestID any
			if cid != "_" {
				contestID = cid
			}
			ovals = append(ovals, map[string]any{
				"option_id": p.oid, "contest_id": contestID,
				"fill": math.Round(p.fill*10000) / 10000, "threshold": threshold, "class": ovalClass,
			})
		}
		var contestID any
		if cid != "_" {
			contestID = cid
		}
		contests = append(contests, map[string]any{
			"contest_id": contestID, "vote_for": n, "class": contestClass,
			"mark_count": nMark, "ovals": ovals,
		})
	}
	return contests
}

func stationClasses(contests []map[string]any) []string {
	found := map[string]struct{}{}
	for _, contest := range contests {
		cls := asString(contest["class"], "")
		ovals := asOptList(contest["ovals"])
		if cls == "overvote" {
			found["overvote"] = struct{}{}
		}
		if cls == "unreadable" {
			found["unreadable"] = struct{}{}
		}
		if cls == "undervote" {
			for _, o := range ovals {
				if asFloat(o["fill"], 0) > 0 {
					found["undervote"] = struct{}{}
					break
				}
			}
		}
		for _, o := range ovals {
			if asString(o["class"], "") == "non-vote" {
				found["non-vote"] = struct{}{}
			}
		}
	}
	out := []string{}
	for _, c := range stationClassOrder {
		if _, ok := found[c]; ok {
			out = append(out, c)
		}
	}
	return out
}

func classCounts(sheets []map[string]any) map[string]int {
	counts := map[string]int{}
	for _, c := range stationClassOrder {
		counts[c] = 0
	}
	for _, sheet := range sheets {
		raw, _ := sheet["classes"].([]string)
		for _, cls := range raw {
			if _, ok := counts[cls]; ok {
				counts[cls]++
			}
		}
	}
	return counts
}

func marginalMarkQueue(reviews map[string]map[string]any, band float64) map[string]any {
	keys := []string{}
	for k := range reviews {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	sheets := []map[string]any{}
	for _, key := range keys {
		rec := reviews[key]
		threshold := asFloat(rec["mark_fill_threshold"], 0.10)
		if threshold <= 0 {
			threshold = 0.10
		}
		fills := asFillMap(rec["fills"])
		contests := classifyContests(fills, asOptList(rec["options"]), asIntMap(rec["vote_for"]), threshold, band, asStrMap(rec["vote_variation"]))
		classes := stationClasses(contests)
		ovals := []map[string]any{}
		for _, contest := range contests {
			for _, oval := range asOptList(contest["ovals"]) {
				if asString(oval["class"], "") == "unreadable" {
					ovals = append(ovals, oval)
				}
			}
		}
		if len(classes) == 0 {
			continue
		}
		inter, _ := rec["interpretations"].([]map[string]any)
		if inter == nil {
			inter = []map[string]any{}
		}
		sheets = append(sheets, map[string]any{
			"@type": "ZTE.MarginalMarkSheet",
			"printed_code": asString(rec["printed_code"], key),
			"oriented_png_sha256": rec["oriented_png_sha256"],
			"options": rec["options"],
			"fills": fills,
			"mark_fill_threshold": threshold,
			"vote_for": rec["vote_for"],
			"ovals": ovals,
			"contests": contests,
			"classes": classes,
			"status": asString(rec["status"], "open"),
			"interpretations": inter,
			"disagreement": rec["disagreement"],
		})
	}
	return map[string]any{
		"@type": "ZTE.MarginalMarkQueue",
		"sheets": sheets,
		"sheet_count": len(sheets),
		"class_counts": classCounts(sheets),
	}
}

func closeContestGallery(reviews map[string]map[string]any, contestID string, band float64) map[string]any {
	wanted := contestID
	seen := map[string]int{}
	cids := []string{}
	ovals := []map[string]any{}
	keys := []string{}
	for k := range reviews {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, key := range keys {
		rec := reviews[key]
		threshold := asFloat(rec["mark_fill_threshold"], 0.10)
		if threshold <= 0 {
			threshold = 0.10
		}
		classified := classifyContests(asFillMap(rec["fills"]), asOptList(rec["options"]), asIntMap(rec["vote_for"]), threshold, band, asStrMap(rec["vote_variation"]))
		for _, contest := range classified {
			cid := asString(contest["contest_id"], "")
			if cid == "" {
				continue
			}
			if _, ok := seen[cid]; !ok {
				seen[cid] = fillInt(contest["vote_for"])
				if seen[cid] == 0 {
					seen[cid] = 1
				}
				cids = append(cids, cid)
			}
			if wanted != "" && cid != wanted {
				continue
			}
			for _, oval := range asOptList(contest["ovals"]) {
				ovals = append(ovals, map[string]any{
					"printed_code": asString(rec["printed_code"], key),
					"oriented_png_sha256": rec["oriented_png_sha256"],
					"contest_id": cid,
					"option_id": oval["option_id"],
					"fill": oval["fill"],
					"class": oval["class"],
					"threshold": oval["threshold"],
				})
			}
		}
	}
	sort.Strings(cids)
	var vf any
	if wanted != "" {
		if n, ok := seen[wanted]; ok {
			vf = n
		}
	}
	var contestOut any
	if wanted != "" {
		contestOut = wanted
	}
	return map[string]any{
		"@type": "ZTE.CloseContestGallery",
		"contest_id": contestOut,
		"vote_for": vf,
		"contests": cids,
		"ovals": ovals,
		"oval_count": len(ovals),
	}
}
