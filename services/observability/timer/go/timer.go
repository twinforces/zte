package timer

import (
	"math"
	"math/rand"
	"sync"
	"time"
)

const (
	defaultSize    = 1028
	defaultAlpha   = 0.015
	rescaleSeconds = 3600.0
	interval       = 5.0
)

var (
	m1Alpha  = 1.0 - math.Exp(-interval/60.0/1.0)
	m5Alpha  = 1.0 - math.Exp(-interval/60.0/5.0)
	m15Alpha = 1.0 - math.Exp(-interval/60.0/15.0)
)

// InterpolatedQuantile is pos = q*(n-1). Not Codahale q*(n+1).
func InterpolatedQuantile(sorted []int, q float64) float64 {
	if q < 0 || q > 1 || math.IsNaN(q) {
		return 0
	}
	n := len(sorted)
	if n == 0 {
		return 0
	}
	if n == 1 {
		return float64(sorted[0])
	}
	pos := q * float64(n-1)
	lo := int(math.Floor(pos))
	hi := int(math.Ceil(pos))
	if hi >= n {
		hi = n - 1
	}
	if lo == hi {
		return float64(sorted[lo])
	}
	frac := pos - float64(lo)
	return float64(sorted[lo]) + frac*(float64(sorted[hi])-float64(sorted[lo]))
}

type ewma struct {
	alpha       float64
	uncounted   int
	rate        float64
	initialized bool
}

func (e *ewma) update(n int) { e.uncounted += n }

func (e *ewma) tick() {
	count := e.uncounted
	e.uncounted = 0
	instant := float64(count) / interval
	if e.initialized {
		e.rate += e.alpha * (instant - e.rate)
	} else {
		e.rate = instant
		e.initialized = true
	}
}

// Meter is count plus 1/5/15 EWMA. Tick every 5s.
type Meter struct {
	count    int
	start    time.Time
	lastTick time.Time
	m1       ewma
	m5       ewma
	m15      ewma
}

func NewMeter() *Meter {
	now := time.Now()
	return &Meter{
		start:    now,
		lastTick: now,
		m1:       ewma{alpha: m1Alpha},
		m5:       ewma{alpha: m5Alpha},
		m15:      ewma{alpha: m15Alpha},
	}
}

func (m *Meter) Mark(n int) {
	m.tickIfNecessary()
	m.count += n
	m.m1.update(n)
	m.m5.update(n)
	m.m15.update(n)
}

func (m *Meter) Tick() {
	m.m1.tick()
	m.m5.tick()
	m.m15.tick()
	m.lastTick = time.Now()
}

func (m *Meter) tickIfNecessary() {
	age := time.Since(m.lastTick).Seconds()
	if age < interval {
		return
	}
	steps := int(age / interval)
	m.lastTick = m.lastTick.Add(time.Duration(float64(steps)*interval) * time.Second)
	if steps > 1000 {
		steps = 1000
	}
	for i := 0; i < steps; i++ {
		m.m1.tick()
		m.m5.tick()
		m.m15.tick()
	}
}

func (m *Meter) MeanRate() float64 {
	if m.count == 0 {
		return 0
	}
	elapsed := time.Since(m.start).Seconds()
	if elapsed < 1e-9 {
		elapsed = 1e-9
	}
	return float64(m.count) / elapsed
}

func (m *Meter) M1() float64  { return m.m1.rate }
func (m *Meter) M5() float64  { return m.m5.rate }
func (m *Meter) M15() float64 { return m.m15.rate }
func (m *Meter) Count() int   { return m.count }

type reservoir struct {
	mu        sync.Mutex
	size      int
	alpha     float64
	values    map[float64]int
	count     int
	start     time.Time
	lastScale time.Time
}

func newReservoir() *reservoir {
	now := time.Now()
	return &reservoir{
		size:      defaultSize,
		alpha:     defaultAlpha,
		values:    map[float64]int{},
		start:     now,
		lastScale: now,
	}
}

func (r *reservoir) update(value int) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.rescaleIfNeeded()
	now := time.Now()
	weight := math.Exp(r.alpha * now.Sub(r.start).Seconds())
	u := rand.Float64()
	if u <= 0 {
		u = 2.225e-308
	}
	priority := weight / u
	r.count++
	if r.count <= r.size || len(r.values) == 0 {
		r.values[priority] = value
		return
	}
	first := math.Inf(1)
	for p := range r.values {
		if p < first {
			first = p
		}
	}
	if first < priority {
		delete(r.values, first)
		r.values[priority] = value
	}
}

func (r *reservoir) snapshot() []int {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.rescaleIfNeeded()
	out := make([]int, 0, len(r.values))
	for _, v := range r.values {
		out = append(out, v)
	}
	return out
}

func (r *reservoir) rescaleIfNeeded() {
	now := time.Now()
	if now.Sub(r.lastScale).Seconds() < rescaleSeconds {
		return
	}
	old := r.start
	r.start = now
	r.lastScale = now
	factor := math.Exp(-r.alpha * r.start.Sub(old).Seconds())
	if factor == 0 {
		r.values = map[float64]int{}
		r.count = 0
		return
	}
	scaled := map[float64]int{}
	for p, v := range r.values {
		scaled[p*factor] = v
	}
	r.values = scaled
	r.count = len(r.values)
}

// Snapshot is one Timer face for /metrics and OTLP.
type Snapshot struct {
	Count    int     `json:"count"`
	Min      int     `json:"min"`
	Max      int     `json:"max"`
	Mean     float64 `json:"mean"`
	P95      float64 `json:"p95"`
	P99      float64 `json:"p99"`
	MeanRate float64 `json:"mean_rate"`
	M1Rate   float64 `json:"m1_rate"`
	M5Rate   float64 `json:"m5_rate"`
	M15Rate  float64 `json:"m15_rate"`
}

// Timer is a decaying histogram plus a Meter.
type Timer struct {
	res  *reservoir
	met  *Meter
	lock sync.Mutex
}

func NewTimer() *Timer {
	return &Timer{res: newReservoir(), met: NewMeter()}
}

func (t *Timer) Update(durationNs int64) {
	t.lock.Lock()
	t.met.Mark(1)
	t.lock.Unlock()
	t.res.update(int(durationNs))
}

func (t *Timer) Tick() { t.met.Tick() }

func (t *Timer) Snapshot() Snapshot {
	t.met.tickIfNecessary()
	vals := t.res.snapshot()
	sortInts(vals)
	n := t.met.Count()
	rates := [4]float64{t.met.MeanRate(), t.met.M1(), t.met.M5(), t.met.M15()}
	if len(vals) == 0 {
		return Snapshot{Count: n, MeanRate: rates[0], M1Rate: rates[1], M5Rate: rates[2], M15Rate: rates[3]}
	}
	sum := 0
	for _, v := range vals {
		sum += v
	}
	return Snapshot{
		Count:    n,
		Min:      vals[0],
		Max:      vals[len(vals)-1],
		Mean:     float64(sum) / float64(len(vals)),
		P95:      InterpolatedQuantile(vals, 0.95),
		P99:      InterpolatedQuantile(vals, 0.99),
		MeanRate: rates[0],
		M1Rate:   rates[1],
		M5Rate:   rates[2],
		M15Rate:  rates[3],
	}
}

func sortInts(a []int) {
	for i := 1; i < len(a); i++ {
		for j := i; j > 0 && a[j-1] > a[j]; j-- {
			a[j-1], a[j] = a[j], a[j-1]
		}
	}
}
