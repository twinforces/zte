package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"sort"
	"strings"
)

func occupancyWiresDoc(setID string, wires []any, asOf string) map[string]any {
	canonical := append([]any(nil), wires...)
	sort.SliceStable(canonical, func(i, j int) bool {
		a, _ := canonical[i].(map[string]any)
		b, _ := canonical[j].(map[string]any)
		ai, _ := a["ballot_id"].(string)
		bi, _ := b["ballot_id"].(string)
		if ai != bi {
			return ai < bi
		}
		aid, _ := a["id"].(string)
		bid, _ := b["id"].(string)
		return aid < bid
	})
	raw, _ := canonicalJSON(canonical)
	sum := sha256.Sum256(raw)
	return map[string]any{
		"@type":        "ZTE.OccupancyWires",
		"image_set_id": setID,
		"wires":        wires,
		"wires_sha256": fmt.Sprintf("%x", sum),
		"as_of":        asOf,
	}
}

// canonicalJSON matches Python json.dumps(obj, sort_keys=True, separators=(",", ":")).
func canonicalJSON(v any) ([]byte, error) {
	switch t := v.(type) {
	case map[string]any:
		keys := make([]string, 0, len(t))
		for k := range t {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		var b strings.Builder
		b.WriteByte('{')
		for i, k := range keys {
			if i > 0 {
				b.WriteByte(',')
			}
			kb, err := json.Marshal(k)
			if err != nil {
				return nil, err
			}
			b.Write(kb)
			b.WriteByte(':')
			vb, err := canonicalJSON(t[k])
			if err != nil {
				return nil, err
			}
			b.Write(vb)
		}
		b.WriteByte('}')
		return []byte(b.String()), nil
	case []any:
		var b strings.Builder
		b.WriteByte('[')
		for i, item := range t {
			if i > 0 {
				b.WriteByte(',')
			}
			ib, err := canonicalJSON(item)
			if err != nil {
				return nil, err
			}
			b.Write(ib)
		}
		b.WriteByte(']')
		return []byte(b.String()), nil
	default:
		var buf bytes.Buffer
		enc := json.NewEncoder(&buf)
		enc.SetEscapeHTML(false)
		if err := enc.Encode(v); err != nil {
			return nil, err
		}
		return bytes.TrimRight(buf.Bytes(), "\n"), nil
	}
}
