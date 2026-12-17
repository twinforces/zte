package main

import (
	"encoding/json"
	"fmt"
	"sort"
	"strings"
)

type mark struct {
	OptionID string `json:"option_id"`
	State    string `json:"state"`
}

type wire struct {
	BallotID string `json:"ballot_id"`
	ID       string `json:"id"`
	Marks    []mark `json:"marks"`
}

func fingerprint(wires []wire) string {
	type row struct {
		ID    string
		Marks string
	}
	rows := make([]row, 0, len(wires))
	for _, w := range wires {
		ms := append([]mark(nil), w.Marks...)
		sort.Slice(ms, func(i, j int) bool {
			if ms[i].OptionID != ms[j].OptionID {
				return ms[i].OptionID < ms[j].OptionID
			}
			return ms[i].State < ms[j].State
		})
		parts := make([]string, len(ms))
		for i, m := range ms {
			parts[i] = m.OptionID + "=" + m.State
		}
		rows = append(rows, row{ID: w.BallotID, Marks: strings.Join(parts, ",")})
	}
	sort.Slice(rows, func(i, j int) bool {
		if rows[i].ID != rows[j].ID {
			return rows[i].ID < rows[j].ID
		}
		return rows[i].Marks < rows[j].Marks
	})
	parts := make([]string, len(rows))
	for i, r := range rows {
		parts[i] = r.ID + ":" + r.Marks
	}
	return strings.Join(parts, "|")
}

func compareOccupancy(reports []report, setID, stamp string) (map[string]any, map[string]any, error) {
	if len(reports) != 3 {
		return nil, nil, fmt.Errorf("agreement needs exactly three counters")
	}
	ids := make([]string, 3)
	seen := map[string]struct{}{}
	fps := make([]string, 3)
	for i, r := range reports {
		if r.CounterID == "" {
			return nil, nil, fmt.Errorf("counter_ids must be distinct")
		}
		if _, ok := seen[r.CounterID]; ok {
			return nil, nil, fmt.Errorf("counter_ids must be distinct")
		}
		seen[r.CounterID] = struct{}{}
		ids[i] = r.CounterID
		var wires []wire
		if err := json.Unmarshal(mustJSON(r.Wires), &wires); err != nil {
			return nil, nil, err
		}
		fps[i] = fingerprint(wires)
	}
	agreed := fps[0] == fps[1] && fps[1] == fps[2]
	status := "disagreed"
	if agreed {
		status = "agreed"
	}
	agreement := map[string]any{
		"@type":        "ZTE.CounterAgreement",
		"image_set_id": setID,
		"status":       status,
		"counter_ids":  ids,
		"decided_at":   stamp,
	}
	if agreed {
		return agreement, nil, nil
	}
	dis := map[string]any{
		"@type":        "ZTE.CounterDisagreement",
		"image_set_id": setID,
		"counter_ids":  ids,
		"summary":      "occupancy WireBallot marks differ; no silent average",
		"detected_at":  stamp,
	}
	return agreement, dis, nil
}

func compareHashes(reports []report, setID, stamp string) (map[string]any, map[string]any, error) {
	if len(reports) != 3 {
		return nil, nil, fmt.Errorf("agreement needs exactly three counters")
	}
	ids := make([]string, 3)
	seen := map[string]struct{}{}
	type triple struct{ a, b, c string }
	var first triple
	agreed := true
	for i, r := range reports {
		if r.CounterID == "" {
			return nil, nil, fmt.Errorf("counter_ids must be distinct")
		}
		if _, ok := seen[r.CounterID]; ok {
			return nil, nil, fmt.Errorf("counter_ids must be distinct")
		}
		seen[r.CounterID] = struct{}{}
		ids[i] = r.CounterID
		t := triple{r.CVR, r.ERR, r.Log}
		if i == 0 {
			first = t
		} else if t != first {
			agreed = false
		}
	}
	status := "disagreed"
	if agreed {
		status = "agreed"
	}
	agreement := map[string]any{
		"@type":        "ZTE.CounterAgreement",
		"image_set_id": setID,
		"status":       status,
		"counter_ids":  ids,
		"decided_at":   stamp,
	}
	if agreed {
		return agreement, nil, nil
	}
	dis := map[string]any{
		"@type":        "ZTE.CounterDisagreement",
		"image_set_id": setID,
		"counter_ids":  ids,
		"summary":      "CVR/ERR/log hashes differ; no silent average",
		"detected_at":  stamp,
	}
	return agreement, dis, nil
}

func hasWires(r report) bool { return r.Wires != nil }
func hasHashes(r report) bool {
	return r.CVR != "" && r.ERR != "" && r.Log != ""
}

func decideAgreement(reports []report, setID, stamp string) (map[string]any, map[string]any, error) {
	occ := true
	hashes := true
	for _, r := range reports {
		if !hasWires(r) {
			occ = false
		}
		if !hasHashes(r) {
			hashes = false
		}
	}
	if !occ && !hashes {
		return nil, nil, fmt.Errorf("need wires or NIST hashes")
	}
	var agr, dis map[string]any
	var err error
	if occ {
		agr, dis, err = compareOccupancy(reports, setID, stamp)
		if err != nil {
			return nil, nil, err
		}
	}
	if hashes {
		hAgr, hDis, err := compareHashes(reports, setID, stamp)
		if err != nil {
			return nil, nil, err
		}
		if agr == nil || (dis == nil && hDis != nil) || dis == nil {
			agr, dis = hAgr, hDis
		}
	}
	return agr, dis, nil
}

func mustJSON(v any) []byte {
	if v == nil {
		return []byte("null")
	}
	b, err := json.Marshal(v)
	if err != nil {
		return []byte("null")
	}
	return b
}
