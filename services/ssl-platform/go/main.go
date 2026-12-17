// zte-ssl-platform checks that this box rejects invalid TLS signatures.
// A successful handshake is not the test. goto fail would pass happy-path.
package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	rep, err := run()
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
	if !rep.OK {
		os.Exit(1)
	}
}
