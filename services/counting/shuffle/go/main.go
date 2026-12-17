// Independent virtual shuffle. Same Fisher–Yates as Python. Not a hopper.
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"io"
	"os"
)

type input struct {
	Seed        string          `json:"seed"`
	CounterID   string          `json:"counter_id"`
	ImageSetID  string          `json:"image_set_id"`
	ShuffledAt  string          `json:"shuffled_at"`
	Items       []json.RawMessage `json:"items"`
}

func itemID(raw json.RawMessage) string {
	var s string
	if err := json.Unmarshal(raw, &s); err == nil {
		return s
	}
	var obj map[string]any
	if err := json.Unmarshal(raw, &obj); err != nil {
		return string(raw)
	}
	for _, k := range []string{"ballot_id", "png_sha256", "id"} {
		if v, ok := obj[k].(string); ok && v != "" {
			return v
		}
	}
	return ""
}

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

func canonicalSHA(ids []string) string {
	b, _ := json.Marshal(ids)
	// json.Marshal has no space; sort_keys not needed for a string slice
	sum := sha256.Sum256(b)
	return fmt.Sprintf("%x", sum)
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
	orderItems := permute(in.Items, in.Seed)
	ids := make([]string, len(orderItems))
	for i, it := range orderItems {
		ids[i] = itemID(it)
	}
	out := map[string]any{
		"record": map[string]any{
			"@type":         "ZTE.VirtualShuffle",
			"image_set_id":  in.ImageSetID,
			"counter_id":    in.CounterID,
			"seed":          in.Seed,
			"order":         ids,
			"order_sha256":  canonicalSHA(ids),
			"shuffled_at":   in.ShuffledAt,
		},
		"items": orderItems,
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
