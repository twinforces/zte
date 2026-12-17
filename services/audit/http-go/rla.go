package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"math"
	"sort"
)

func permuteRLA(ids []string, seed string) []string {
	out := append([]string(nil), ids...)
	n := len(out)
	for i := n - 1; i > 0; i-- {
		sum := sha256.Sum256([]byte(fmt.Sprintf("zte-rla:%s:%d", seed, i)))
		j := int(binary.BigEndian.Uint64(sum[:8]) % uint64(i+1))
		out[i], out[j] = out[j], out[i]
	}
	return out
}

func comparisonN(alpha, margin float64, universe int) (int, error) {
	if !(alpha > 0 && alpha < 1) {
		return 0, fmt.Errorf("alpha_knob")
	}
	if !(margin > 0 && margin <= 1) {
		return 0, fmt.Errorf("diluted_margin")
	}
	if universe < 1 {
		return 0, fmt.Errorf("empty_universe")
	}
	n := int(math.Ceil(math.Log(alpha) / math.Log(1.0-margin)))
	if n < 1 {
		n = 1
	}
	if n > universe {
		n = universe
	}
	return n, nil
}

func uniqueIDs(ids []string) []string {
	seen := map[string]struct{}{}
	out := []string{}
	for _, id := range ids {
		if _, ok := seen[id]; ok {
			continue
		}
		seen[id] = struct{}{}
		out = append(out, id)
	}
	return out
}

func orderSHA(order []string) string {
	raw, _ := json.Marshal(order)
	sum := sha256.Sum256(raw)
	return fmt.Sprintf("%x", sum)
}

func occupancyFP(wire map[string]any) string {
	bid, _ := wire["ballot_id"].(string)
	marks, _ := wire["marks"].([]any)
	type pair struct{ a, b string }
	rows := []pair{}
	for _, m := range marks {
		mm, _ := m.(map[string]any)
		oid, _ := mm["option_id"].(string)
		st, _ := mm["state"].(string)
		rows = append(rows, pair{oid, st})
	}
	sort.Slice(rows, func(i, j int) bool {
		if rows[i].a != rows[j].a {
			return rows[i].a < rows[j].a
		}
		return rows[i].b < rows[j].b
	})
	s := bid + ":"
	for _, r := range rows {
		s += r.a + "=" + r.b + ","
	}
	return s
}

func asFloat(v any) (float64, bool) {
	switch t := v.(type) {
	case float64:
		return t, true
	case int:
		return float64(t), true
	case json.Number:
		n, err := t.Float64()
		return n, err == nil
	default:
		return 0, false
	}
}

func asInt(v any) (int, bool) {
	switch t := v.(type) {
	case float64:
		return int(t), true
	case int:
		return t, true
	case json.Number:
		n, err := t.Int64()
		return int(n), err == nil
	default:
		return 0, false
	}
}

func strList(v any) []string {
	arr, ok := v.([]any)
	if !ok {
		return nil
	}
	out := make([]string, 0, len(arr))
	for _, x := range arr {
		s, _ := x.(string)
		out = append(out, s)
	}
	return out
}
