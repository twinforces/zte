// Independent occupancy agreement. Does not classify marks. Does not average.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
	"sort"
	"strings"
)

type mark struct {
	OptionID string `json:"option_id"`
	State    string `json:"state"`
}

type wire struct {
	BallotID string `json:"ballot_id"`
	Marks    []mark `json:"marks"`
}

type report struct {
	CounterID string `json:"counter_id"`
	Wires     []wire `json:"wires"`
}

type input struct {
	ImageSetID string   `json:"image_set_id"`
	DecidedAt  string   `json:"decided_at"`
	Reports    []report `json:"reports"`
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

func main() {
	raw, err := io.ReadAll(os.Stdin)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	var in input
	if err := json.Unmarshal(raw, &in); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if len(in.Reports) != 3 {
		fmt.Fprintln(os.Stderr, "agreement needs exactly three counters")
		os.Exit(1)
	}
	ids := make([]string, 3)
	seen := map[string]struct{}{}
	fps := make([]string, 3)
	for i, r := range in.Reports {
		ids[i] = r.CounterID
		if _, ok := seen[r.CounterID]; ok || r.CounterID == "" {
			fmt.Fprintln(os.Stderr, "counter_ids must be distinct")
			os.Exit(1)
		}
		seen[r.CounterID] = struct{}{}
		fps[i] = fingerprint(r.Wires)
	}
	agreed := fps[0] == fps[1] && fps[1] == fps[2]
	status := "disagreed"
	if agreed {
		status = "agreed"
	}
	out := map[string]any{
		"agreement": map[string]any{
			"@type":        "ZTE.CounterAgreement",
			"image_set_id": in.ImageSetID,
			"status":       status,
			"counter_ids":  ids,
			"decided_at":   in.DecidedAt,
		},
		"disagreement": nil,
	}
	if !agreed {
		out["disagreement"] = map[string]any{
			"@type":        "ZTE.CounterDisagreement",
			"image_set_id": in.ImageSetID,
			"counter_ids":  ids,
			"summary":      "occupancy WireBallot marks differ; no silent average",
			"detected_at":  in.DecidedAt,
		}
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
