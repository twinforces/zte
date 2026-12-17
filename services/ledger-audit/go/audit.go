package main

import (
	"encoding/json"
	"fmt"
	"os"
	"sort"
	"time"
)

// Fact is one command that last-wrote a store key. Only commands mutate.
type Fact struct {
	Key          string `json:"key"`
	ValueSHA256  string `json:"value_sha256"`
	ActorKeyID   string `json:"actor_key_id"`
	Command      string `json:"command"`
}

// Journal is the signed-command view of the roll.
type Journal struct {
	Commands []Fact `json:"commands"`
}

// Store is what a peer (or CouchDB) is serving. Keys map to value SHA-256.
type Store struct {
	Keys map[string]string `json:"keys"`
}

// Drift is one key that is not the last command.
type Drift struct {
	Key            string `json:"key"`
	JournalSHA256  string `json:"journal_sha256,omitempty"`
	StoreSHA256    string `json:"store_sha256,omitempty"`
	Kind           string `json:"kind"`
}

// Report is ZTE.StoreDrift.
type Report struct {
	Type      string  `json:"@type"`
	Drifted   bool    `json:"drifted"`
	CheckedAt string  `json:"checked_at"`
	Drifts    []Drift `json:"drifts"`
}

func replay(j Journal) map[string]Fact {
	out := map[string]Fact{}
	for _, f := range j.Commands {
		if f.Key == "" {
			continue
		}
		out[f.Key] = f
	}
	return out
}

func Diff(j Journal, s Store) Report {
	want := replay(j)
	if s.Keys == nil {
		s.Keys = map[string]string{}
	}
	seen := map[string]struct{}{}
	var drifts []Drift
	for k, f := range want {
		seen[k] = struct{}{}
		got := s.Keys[k]
		if got != f.ValueSHA256 {
			kind := "mismatch"
			if got == "" {
				kind = "missing_in_store"
			}
			drifts = append(drifts, Drift{
				Key: k, JournalSHA256: f.ValueSHA256, StoreSHA256: got, Kind: kind,
			})
		}
	}
	for k, got := range s.Keys {
		if _, ok := seen[k]; ok {
			continue
		}
		drifts = append(drifts, Drift{
			Key: k, StoreSHA256: got, Kind: "uncommanded",
		})
	}
	sort.Slice(drifts, func(i, j int) bool { return drifts[i].Key < drifts[j].Key })
	if drifts == nil {
		drifts = []Drift{}
	}
	return Report{
		Type:      "ZTE.StoreDrift",
		Drifted:   len(drifts) > 0,
		CheckedAt: time.Now().UTC().Format(time.RFC3339),
		Drifts:    drifts,
	}
}

func loadJSON(path string, v any) error {
	b, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	return json.Unmarshal(b, v)
}

func run(journalPath, storePath string) (Report, error) {
	var j Journal
	var s Store
	if err := loadJSON(journalPath, &j); err != nil {
		return Report{}, fmt.Errorf("journal: %w", err)
	}
	if err := loadJSON(storePath, &s); err != nil {
		return Report{}, fmt.Errorf("store: %w", err)
	}
	return Diff(j, s), nil
}
