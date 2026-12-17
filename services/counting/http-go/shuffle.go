package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
)

func permute(items []json.RawMessage, seed string) []json.RawMessage {
	out := append([]json.RawMessage(nil), items...)
	n := len(out)
	for i := n - 1; i > 0; i-- {
		sum := sha256.Sum256([]byte(fmt.Sprintf("zte-count:%s:%d", seed, i)))
		j := int(binary.BigEndian.Uint64(sum[:8]) % uint64(i+1))
		out[i], out[j] = out[j], out[i]
	}
	return out
}

func itemID(raw json.RawMessage) string {
	var s string
	if err := json.Unmarshal(raw, &s); err == nil {
		return s
	}
	var obj map[string]any
	if err := json.Unmarshal(raw, &obj); err != nil {
		return ""
	}
	for _, k := range []string{"ballot_id", "png_sha256", "id"} {
		if v, ok := obj[k].(string); ok && v != "" {
			return v
		}
	}
	return ""
}

func virtualShuffle(items []json.RawMessage, seed, counterID, setID, at string) map[string]any {
	orderItems := permute(items, seed)
	ids := make([]string, len(orderItems))
	for i, it := range orderItems {
		ids[i] = itemID(it)
	}
	raw, _ := json.Marshal(ids)
	sum := sha256.Sum256(raw)
	return map[string]any{
		"record": map[string]any{
			"@type":        "ZTE.VirtualShuffle",
			"image_set_id": setID,
			"counter_id":   counterID,
			"seed":         seed,
			"order":        ids,
			"order_sha256": fmt.Sprintf("%x", sum),
			"shuffled_at":  at,
		},
		"items": orderItems,
	}
}
