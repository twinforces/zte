package timer

import (
	"encoding/json"
	"net/http"
	"regexp"
	"strings"
	"sync"
	"time"
)

var opName = regexp.MustCompile(`^[A-Za-z][A-Za-z0-9]*$`)

var actorKey = regexp.MustCompile(`^[A-Za-z0-9._-]{1,128}$`)

// SanitizeActor keeps enrolled PIV-shaped ids. Voter ids must not be sent.
func SanitizeActor(s string) string {
	s = strings.TrimSpace(s)
	if actorKey.MatchString(s) {
		return s
	}
	return ""
}

var staticSeg = map[string]string{
	"health":         "health",
	"metrics":        "metrics",
	"objects":        "objects",
	"writein-crops":  "writein_crops",
	"preview":        "preview",
	"public":         "other",
}

// MeterName is method.op. Path ids never enter the name.
func MeterName(path, method string) string {
	m := strings.ToLower(strings.TrimSpace(method))
	if m == "" {
		m = "get"
	}
	p := strings.Trim(path, "/")
	if i := strings.IndexByte(p, '?'); i >= 0 {
		p = p[:i]
	}
	segs := []string{}
	for _, s := range strings.Split(p, "/") {
		if s != "" {
			segs = append(segs, s)
		}
	}
	if len(segs) >= 2 && segs[0] == "commands" && opName.MatchString(segs[1]) {
		return "command." + segs[1]
	}
	if len(segs) >= 2 && segs[0] == "queries" && opName.MatchString(segs[1]) {
		return "query." + segs[1]
	}
	if len(segs) > 0 {
		if alias, ok := staticSeg[segs[0]]; ok {
			return m + "." + alias
		}
	}
	return m + ".other"
}

func getMeter(m map[string]*Meter, name string) *Meter {
	t := m[name]
	if t == nil {
		t = NewMeter()
		m[name] = t
	}
	return t
}

func meterCount(m map[string]*Meter, name string) int {
	if t := m[name]; t != nil {
		return t.Count()
	}
	return 0
}

// Registry holds named Timers. Voter/fact ids never become keys.
// Command meters may nest by_actor for enrolled PIV ids (hostname-shaped).
type Registry struct {
	mu      sync.Mutex
	timers  map[string]*Timer
	success map[string]*Meter
	errors  map[string]*Meter
	byActor map[string]map[string]*Meter
}

func NewRegistry() *Registry {
	return &Registry{
		timers:  map[string]*Timer{},
		success: map[string]*Meter{},
		errors:  map[string]*Meter{},
		byActor: map[string]map[string]*Meter{},
	}
}

func (r *Registry) Observe(name string, d time.Duration, status int) {
	r.ObserveActor(name, d, status, "")
}

func (r *Registry) ObserveActor(name string, d time.Duration, status int, actor string) {
	r.mu.Lock()
	t := r.timers[name]
	if t == nil {
		t = NewTimer()
		r.timers[name] = t
	}
	if status >= 400 {
		getMeter(r.errors, name).Mark(1)
	} else {
		getMeter(r.success, name).Mark(1)
	}
	if strings.HasPrefix(name, "command.") {
		if a := SanitizeActor(actor); a != "" {
			inner := r.byActor[name]
			if inner == nil {
				inner = map[string]*Meter{}
				r.byActor[name] = inner
			}
			getMeter(inner, a).Mark(1)
		}
	}
	r.mu.Unlock()
	t.Update(d.Nanoseconds())
}

func (r *Registry) Export() map[string]any {
	r.mu.Lock()
	defer r.mu.Unlock()
	meters := map[string]any{}
	for name, t := range r.timers {
		snap := t.Snapshot()
		errN := meterCount(r.errors, name)
		okN := meterCount(r.success, name)
		row := map[string]any{
			"count": snap.Count, "p95": snap.P95, "p99": snap.P99,
			"mean_rate": snap.MeanRate, "m1_rate": snap.M1Rate,
			"m5_rate": snap.M5Rate, "m15_rate": snap.M15Rate,
			"success": okN, "error": errN,
			"error_rate": ErrorRate(errN, snap.Count),
		}
		if inner := r.byActor[name]; len(inner) > 0 {
			actors := map[string]any{}
			for k, m := range inner {
				actors[k] = map[string]any{"count": m.Count(), "m1_rate": m.M1()}
			}
			row["by_actor"] = actors
		}
		meters[name] = row
	}
	return map[string]any{
		"body": map[string]any{"@type": "ZTE.TimerSnapshot", "meters": meters},
	}
}

type statusWriter struct {
	http.ResponseWriter
	status int
}

func (s *statusWriter) WriteHeader(code int) {
	s.status = code
	s.ResponseWriter.WriteHeader(code)
}

// Wrap times every CQRS HTTP request. GET /metrics is the snapshot.
func Wrap(reg *Registry, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == http.MethodGet && r.URL.Path == "/metrics" {
			start := time.Now()
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("Cache-Control", "no-store")
			w.WriteHeader(http.StatusOK)
			_ = json.NewEncoder(w).Encode(reg.Export())
			reg.Observe("get.metrics", time.Since(start), 200)
			return
		}
		name := MeterName(r.URL.Path, r.Method)
		start := time.Now()
		sw := &statusWriter{ResponseWriter: w, status: 200}
		next.ServeHTTP(sw, r)
		reg.ObserveActor(name, time.Since(start), sw.status, r.Header.Get("X-ZTE-Actor-Key-Id"))
	})
}
