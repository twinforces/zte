// zte-ledger-audit compares a command journal to a store snapshot.
// Extra store keys are uncommanded (CouchDB poke). One language: Go.
package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintln(os.Stderr, "usage: zte-ledger-audit <journal.json> <store.json>")
		os.Exit(2)
	}
	rep, err := run(os.Args[1], os.Args[2])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(rep); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	if rep.Drifted {
		os.Exit(1)
	}
}
