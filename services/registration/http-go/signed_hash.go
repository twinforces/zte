package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
)

func signedHashBody() map[string]any {
	counters := occupancyCounters()
	components := make([]map[string]any, 0, len(counters))
	missing := make([]string, 0)
	for _, c := range counters {
		name, _ := c["name"].(string)
		if c["binary_sha256"] == nil {
			missing = append(missing, name)
		}
		components = append(components, map[string]any{
			"name":          name,
			"language":      c["language"],
			"source_sha256": c["source_sha256"],
			"binary_sha256": c["binary_sha256"],
		})
	}
	payload := map[string]any{
		"product":      "ZTE",
		"components":   components,
		"style_hashes": []map[string]any{},
	}
	raw, err := json.Marshal(payload)
	if err != nil {
		raw = []byte("{}")
	}
	sum := sha256.Sum256(raw)
	return map[string]any{
		"@type":              "ZTE.SignedHashValidation",
		"standard":           "VVSG 2.0 TA3.2-E",
		"product":            "ZTE",
		"report_sha256":      hex.EncodeToString(sum[:]),
		"components":         components,
		"style_hashes":       []map[string]any{},
		"dont_know_binaries": missing,
		"note":               "Hex of SHA-256 of canonical component hashes. Empty binary is Don't Know, not a failed gather. Not check.voting.works.",
	}
}
