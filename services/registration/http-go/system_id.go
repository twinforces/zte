package main

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
)

func fileSHA256(path string) any {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil
	}
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func repoRoot() string {
	p, err := findMatrixPath()
	if err != nil {
		if wd, werr := os.Getwd(); werr == nil {
			return wd
		}
		return ""
	}
	return filepath.Dir(filepath.Dir(filepath.Dir(p)))
}

func occupancyCounters() []map[string]any {
	root := repoRoot()
	specs := []struct{ name, lang, src, bin string }{
		{"zte-counter-cpp", "C++", "services/counters/cpp/counter.cpp", "services/counters/cpp/build/zte-counter-cpp"},
		{"zte-counter-go", "Go", "services/counters/go/main.go", "services/counters/go/build/zte-counter-go"},
		{"zte-counter-rust", "Rust", "services/counters/rust/src/main.rs", "services/counters/rust/target/release/zte-counter-rust"},
	}
	out := make([]map[string]any, 0, len(specs))
	for _, s := range specs {
		out = append(out, map[string]any{
			"name":          s.name,
			"language":      s.lang,
			"source_sha256": fileSHA256(filepath.Join(root, s.src)),
			"binary_sha256": fileSHA256(filepath.Join(root, s.bin)),
		})
	}
	return out
}
