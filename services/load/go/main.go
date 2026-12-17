// zte-load is the election-day CQRS cannon. One language: Go.
// Python is correctness. This process has to outrun the servers.
package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"sync"
	"sync/atomic"
	"time"

	timer "zte-timer"
)

var wire = []any{
	map[string]any{
		"ballot_id": "U-LOAD",
		"marks": []any{
			map[string]any{"option_id": "ada", "state": "no_mark"},
			map[string]any{"option_id": "dan", "state": "mark"},
		},
	},
}

var pngA = []byte{
	0x89, 'P', 'N', 'G', 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d,
	0x49, 0x48, 0x44, 0x52, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
	0x08, 0x06, 0x00, 0x00, 0x00, 0x1f, 0x15, 0xc4, 0x89, 0x00, 0x00, 0x00,
	0x0a, 0x49, 0x44, 0x41, 0x54, 0x78, 0x9c, 0x63, 0x00, 0x01, 0x00, 0x00,
	0x05, 0x00, 0x01, 0x0d, 0x0a, 0x2d, 0xb4, 0x00, 0x00, 0x00, 0x00, 0x49,
	0x45, 0x4e, 0x44, 0xae, 0x42, 0x60, 0x82,
}

type result struct {
	Scenario    string  `json:"scenario"`
	Iterations  int     `json:"iterations"`
	Concurrency int     `json:"concurrency"`
	Requests    int     `json:"requests"`
	Errors      int     `json:"errors"`
	ErrorRate   float64 `json:"error_rate"`
	P95Ns       float64 `json:"p95_ns"`
	ElapsedNs   int64   `json:"elapsed_ns"`
	RPS         float64 `json:"rps"`
}

func main() {
	url := flag.String("url", "http://127.0.0.1:8002", "CQRS base URL")
	scenario := flag.String("scenario", "counting", "counting | capture-door | capture-scan | registration-read")
	n := flag.Int("n", 32, "iterations")
	c := flag.Int("c", 8, "concurrency")
	flag.Parse()
	if *n < 1 || *c < 1 {
		os.Exit(2)
	}
	switch *scenario {
	case "counting", "capture-door", "capture-scan", "registration-read":
	default:
		fmt.Fprintln(os.Stderr, "unknown scenario")
		os.Exit(2)
	}
	client := &http.Client{
		Timeout: 8 * time.Second,
		Transport: &http.Transport{
			MaxIdleConns:        *c * 4,
			MaxIdleConnsPerHost: *c * 4,
		},
	}
	reg := timer.NewRegistry()
	var seq uint64
	var reqs, errs atomic.Int64
	work := func() {
		id := atomic.AddUint64(&seq, 1)
		switch *scenario {
		case "counting":
			_ = counting(client, *url, id, reg, &reqs, &errs)
		case "capture-door":
			_ = captureDoor(client, *url, id, reg, &reqs, &errs)
		case "capture-scan":
			_ = captureScan(client, *url, id, reg, &reqs, &errs)
		case "registration-read":
			_ = registrationRead(client, *url, reg, &reqs, &errs)
		}
	}
	start := time.Now()
	var wg sync.WaitGroup
	ch := make(chan struct{}, *n)
	for i := 0; i < *n; i++ {
		ch <- struct{}{}
	}
	close(ch)
	for i := 0; i < *c; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range ch {
				work()
			}
		}()
	}
	wg.Wait()
	elapsed := time.Since(start)
	snap := reg.Export()
	p95 := 0.0
	if body, ok := snap["body"].(map[string]any); ok {
		if meters, ok := body["meters"].(map[string]any); ok {
			for _, v := range meters {
				row, _ := v.(map[string]any)
				if p, ok := row["p95"].(float64); ok && p > p95 {
					p95 = p
				}
			}
		}
	}
	out := result{
		Scenario:    *scenario,
		Iterations:  *n,
		Concurrency: *c,
		Requests:    int(reqs.Load()),
		Errors:      int(errs.Load()),
		ErrorRate:   timer.ErrorRate(int(errs.Load()), int(reqs.Load())),
		P95Ns:       p95,
		ElapsedNs:   elapsed.Nanoseconds(),
	}
	if elapsed.Seconds() > 0 {
		out.RPS = float64(out.Requests) / elapsed.Seconds()
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	_ = enc.Encode(out)
}

func counting(c *http.Client, base string, id uint64, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	set := fmt.Sprintf("set-%d", id)
	for _, cid := range []string{"cpp", "go", "rust"} {
		body := map[string]any{
			"counter_id": cid, "image_set_id": set, "wires": wire,
		}
		if err := post(c, base+"/commands/RecordCounterReport", body, 200, reg, reqs, errs); err != nil {
			return err
		}
	}
	return get(c, base+"/queries/CounterAgreement?id="+set, 200, reg, reqs, errs)
}

func captureDoor(c *http.Client, base string, id uint64, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	pid := fmt.Sprintf("person-%d", id)
	if err := post(c, base+"/commands/RecordCheckIn", map[string]any{"person_id": pid}, 200, reg, reqs, errs); err != nil {
		return err
	}
	return post(c, base+"/commands/RecordBallotIssued", map[string]any{
		"person_id": pid, "printed_code": fmt.Sprintf("U-%d", id),
	}, 200, reg, reqs, errs)
}

func captureScan(c *http.Client, base string, id uint64, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	a := append(append([]byte{}, pngA...), byte(id), byte(id>>8), 0)
	b := append(append([]byte{}, pngA...), byte(id), byte(id>>8), 1)
	shaA, err := putPNG(c, base, a, reg, reqs, errs)
	if err != nil {
		return err
	}
	shaB, err := putPNG(c, base, b, reg, reqs, errs)
	if err != nil {
		return err
	}
	w := wire[0]
	book := map[string]any{"faces": []any{}}
	return post(c, base+"/commands/CommitImagePair", map[string]any{
		"png_sha256_a": shaA, "png_sha256_b": shaB, "book": book,
		"wire_a": w, "wire_b": w, "pair_id": fmt.Sprintf("pair-%d", id),
	}, 200, reg, reqs, errs)
}

func registrationRead(c *http.Client, base string, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	if err := get(c, base+"/health", 200, reg, reqs, errs); err != nil {
		return err
	}
	return get(c, base+"/queries/PublicAggregates", 200, reg, reqs, errs)
}

func post(c *http.Client, url string, body map[string]any, want int, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	raw, _ := json.Marshal(map[string]any{"body": body})
	return do(c, http.MethodPost, url, "application/json", raw, want, reg, reqs, errs)
}

func get(c *http.Client, url string, want int, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	return do(c, http.MethodGet, url, "", nil, want, reg, reqs, errs)
}

func putPNG(c *http.Client, base string, png []byte, reg *timer.Registry, reqs, errs *atomic.Int64) (string, error) {
	start := time.Now()
	req, err := http.NewRequest(http.MethodPut, base+"/objects", bytes.NewReader(png))
	if err != nil {
		return "", err
	}
	req.Header.Set("Content-Type", "image/png")
	resp, err := c.Do(req)
	d := time.Since(start)
	reqs.Add(1)
	status := 599
	if err == nil {
		status = resp.StatusCode
	}
	reg.Observe("put.objects", d, status)
	if err != nil {
		errs.Add(1)
		return "", err
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(resp.Body)
	if status >= 400 {
		errs.Add(1)
		return "", fmt.Errorf("put %d", status)
	}
	var out map[string]any
	_ = json.Unmarshal(b, &out)
	sha, _ := out["png_sha256"].(string)
	if sha == "" {
		errs.Add(1)
		return "", fmt.Errorf("missing sha")
	}
	return sha, nil
}

func do(c *http.Client, method, url, ctype string, body []byte, want int, reg *timer.Registry, reqs, errs *atomic.Int64) error {
	start := time.Now()
	var rdr io.Reader
	if body != nil {
		rdr = bytes.NewReader(body)
	}
	req, err := http.NewRequest(method, url, rdr)
	if err != nil {
		return err
	}
	if ctype != "" {
		req.Header.Set("Content-Type", ctype)
	}
	resp, err := c.Do(req)
	d := time.Since(start)
	reqs.Add(1)
	status := 599
	if err == nil {
		status = resp.StatusCode
	}
	reg.Observe(timer.MeterName(req.URL.Path, method), d, status)
	if err != nil {
		errs.Add(1)
		return err
	}
	io.Copy(io.Discard, resp.Body)
	resp.Body.Close()
	if status != want {
		errs.Add(1)
		return fmt.Errorf("%s %s -> %d want %d", method, url, status, want)
	}
	return nil
}
