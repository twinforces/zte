package main

import (
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"sync"
	"time"
)

func utcNow() string {
	return time.Now().UTC().Format("2006-01-02T15:04:05Z")
}

func sha256Hex(b []byte) string {
	sum := sha256.Sum256(b)
	return fmt.Sprintf("%x", sum)
}

func permute(items [][]byte, seed string) [][]byte {
	out := append([][]byte(nil), items...)
	n := len(out)
	for i := n - 1; i > 0; i-- {
		sum := sha256.Sum256([]byte(fmt.Sprintf("%s:%d", seed, i)))
		j := int(binary.BigEndian.Uint64(sum[:8]) % uint64(i+1))
		out[i], out[j] = out[j], out[i]
	}
	return out
}

type captureStore struct {
	mu            sync.Mutex
	objects       map[string][]byte
	hopper        [][]byte
	captures      []map[string]any
	commitments   []map[string]any
	disagreements []map[string]any
	strays        []map[string]any
	duplicates    []map[string]any
	badSigs       []map[string]any
	substitutions []map[string]any
	checkIns      []string
	issued        []map[string]any
	walkaways     []string
	voids         []map[string]any
	provisionals    []string
	mailCounted     []string
	reconciliations []map[string]any
	unused          int
	role          string
	published     map[string]struct{}
	publishedSets map[string]map[string]any
	reviews       map[string]map[string]any
}

func newCaptureStore() *captureStore {
	return &captureStore{
		objects:       map[string][]byte{},
		role:          "a",
		published:     map[string]struct{}{},
		publishedSets: map[string]map[string]any{},
		reviews:       map[string]map[string]any{},
	}
}

func contains(list []string, id string) bool {
	for _, x := range list {
		if x == id {
			return true
		}
	}
	return false
}
