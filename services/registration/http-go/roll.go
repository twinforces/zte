package main

import (
	"encoding/json"
	"sort"
	"strings"
	"sync"
	"time"
)

var bootstrapSeats = []string{"gov", "party-a", "party-b", "civic", "auditor"}

type voter struct {
	ID         string
	Given      string
	Family     string
	Precinct   string
	Valid      bool
	CreatedAt  string
	Extra      map[string]any
}

type proposal struct {
	ID        string
	Command   string
	Body      map[string]any
	Status    string
	CreatedAt string
	Sigs      map[string]string // seat -> actor
	Shrink    bool
}

type hwKey struct {
	Seat        string
	Valid       bool
	Scope       string
	Email       string
	Role        string
	VouchedBy   string
	MayEnroll   *string
	MayCommands *string
}

type ledger struct {
	mu       sync.Mutex
	seats    map[string]string
	keys     map[string]*hwKey
	proposals map[string]*proposal
	voters   map[string]*voter
	frozen   map[string]*voter
	cutoff   string
	idem       map[string]map[string]any
	facts         []map[string]any
	compensations []map[string]any
	contests   map[string]map[string]any
	parties    map[string]map[string]any
	nist       map[string]map[string]any
	envelopes  map[string]*canaryEnv
	slips      map[string]bool
	claims     map[string]map[string]any
	committedU map[string]bool
	challenges map[string]bool
	revoked    revokedCache
}

type canaryEnv struct {
	precinct, hour string
	stuffed, remaining int
	slipIDs []string
}

func newLedger() *ledger {
	seats := map[string]string{}
	keys := map[string]*hwKey{}
	for _, s := range bootstrapSeats {
		seats[s] = s
		keys[s] = &hwKey{Seat: s, Valid: true, Scope: "*", Role: "official"}
	}
	return &ledger{
		seats:     seats,
		keys:      keys,
		proposals: map[string]*proposal{},
		voters:    map[string]*voter{},
		frozen:    map[string]*voter{},
		idem:       map[string]map[string]any{},
		facts:         []map[string]any{},
		compensations: []map[string]any{},
		contests:      map[string]map[string]any{},
		parties:       map[string]map[string]any{},
		nist:          map[string]map[string]any{},
		envelopes:  map[string]*canaryEnv{},
		slips:      map[string]bool{},
		claims:     map[string]map[string]any{},
		committedU: map[string]bool{},
		challenges: map[string]bool{},
		revoked:    revokedCache{ttl: revokeTTL(), ids: map[string]struct{}{}},
	}
}

func (l *ledger) refreshRevoked() {
	if !l.revoked.loaded.IsZero() && time.Since(l.revoked.loaded) < l.revoked.ttl {
		return
	}
	ids := map[string]struct{}{}
	for id, k := range l.keys {
		if k != nil && !k.Valid {
			ids[id] = struct{}{}
		}
	}
	l.revoked.ids = ids
	l.revoked.loaded = time.Now()
}

func (l *ledger) seatFor(key string) string {
	if key == "" {
		return ""
	}
	l.refreshRevoked()
	if l.revoked.has(key) {
		return ""
	}
	k := l.keys[key]
	if k == nil || !k.Valid {
		return ""
	}
	return k.Seat
}

func (l *ledger) roleFor(key string) string {
	k := l.keys[key]
	if k == nil || k.Role == "" {
		return "official"
	}
	return k.Role
}

func (l *ledger) inScope(key, precinct string) bool {
	if precinct == "" {
		return true
	}
	k := l.keys[key]
	if k == nil {
		return false
	}
	scope := strings.TrimSpace(k.Scope)
	if scope == "" {
		scope = "*"
	}
	if scope == "*" {
		return true
	}
	for _, p := range strings.Split(scope, ",") {
		if strings.TrimSpace(p) == precinct {
			return true
		}
	}
	return false
}

func (l *ledger) liveCount(seat string) int {
	n := 0
	for _, k := range l.keys {
		if k.Valid && k.Seat == seat {
			n++
		}
	}
	return n
}

func (l *ledger) note(factType, actor string, body map[string]any) {
	cp := map[string]any{}
	for k, v := range body {
		cp[k] = v
	}
	if str(cp["id"]) == "" {
		cp["id"] = uuidv7()
	}
	if str(cp["@type"]) == "" {
		cp["@type"] = factType
	}
	if str(cp["at"]) == "" {
		cp["at"] = utcNow()
	}
	if actor != "" && str(cp["actor_key_id"]) == "" {
		cp["actor_key_id"] = actor
	}
	cp["fact_type"] = factType
	l.facts = append(l.facts, cp)
}

func (l *ledger) history(id string) []map[string]any {
	needle := `"` + id + `"`
	lines := []map[string]any{}
	for _, f := range l.facts {
		raw, _ := json.Marshal(f)
		if str(f["id"]) != id && !strings.Contains(string(raw), needle) {
			continue
		}
		why := str(f["reason"])
		if why == "" {
			why = str(f["Description"])
		}
		what := str(f["@type"])
		if what == "" {
			what = str(f["fact_type"])
		}
		who := str(f["actor_key_id"])
		if who == "" {
			who = str(f["key_id"])
		}
		lines = append(lines, map[string]any{
			"@type":   "ZTE.HistoryLine",
			"fact_id": str(f["id"]),
			"who":     who,
			"what":    what,
			"when":    str(f["at"]),
			"why":     why,
			"body":    f,
		})
	}
	return lines
}

func (l *ledger) propose(command string, body map[string]any, seat, actor, idem string, shrink bool) map[string]any {
	pid := uuidv7()
	p := &proposal{
		ID: pid, Command: command, Body: body, Status: "pending",
		CreatedAt: utcNow(), Sigs: map[string]string{seat: actor}, Shrink: shrink,
	}
	l.proposals[pid] = p
	m, n := policyMN()
	out := map[string]any{
		"accepted": true, "ledger_tx_id": pid, "proposal_id": pid,
		"status": "pending", "signatures": 1, "m": m, "n": n,
	}
	if idem != "" {
		l.idem[idem] = out
	}
	return out
}

func (l *ledger) endorse(pid, seat, actor, idem string) (map[string]any, int, string) {
	p := l.proposals[pid]
	if p == nil {
		return nil, 404, "not_found"
	}
	if p.Status != "pending" {
		return nil, 409, "not_pending"
	}
	if _, ok := p.Sigs[seat]; ok {
		return nil, 409, "duplicate_seat"
	}
	p.Sigs[seat] = actor
	need, total := policyMN()
	n := len(p.Sigs)
	if n < need {
		out := map[string]any{
			"accepted": true, "ledger_tx_id": pid, "proposal_id": pid,
			"status": "pending", "signatures": n, "m": need, "n": total,
		}
		if idem != "" {
			l.idem[idem] = out
		}
		return out, 200, ""
	}
	extra, errCode := l.apply(p)
	if errCode != "" {
		return nil, 409, errCode
	}
	p.Status = "accepted"
	tx := uuidv7()
	out := map[string]any{
		"accepted": true, "ledger_tx_id": tx, "proposal_id": pid,
		"status": "accepted", "signatures": n, "m": need, "n": total,
	}
	for k, v := range extra {
		out[k] = v
	}
	if idem != "" {
		l.idem[idem] = out
	}
	return out, 200, ""
}

func (l *ledger) apply(p *proposal) (map[string]any, string) {
	body := p.Body
	if p.Command == "RegisterVoter" {
		vid := uuidv7()
		now := utcNow()
		v := &voter{
			ID: vid,
			Given: str(body["given_name"]),
			Family: str(body["family_name"]),
			Precinct: str(body["precinct_id"]),
			Valid: true,
			CreatedAt: now,
			Extra: body,
		}
		l.voters[vid] = v
		actor := ""
		for _, a := range p.Sigs {
			actor = a
		}
		l.note("ZTE.RegisterVoter", actor, map[string]any{
			"id": vid, "voter_id": vid, "given_name": v.Given, "family_name": v.Family,
			"precinct_id": v.Precinct,
		})
		return map[string]any{"voter_id": vid}, ""
	}
	if p.Command == "SoftDeleteVoter" {
		rid := str(body["record_id"])
		v := l.voters[rid]
		if v == nil {
			return nil, "apply_failed"
		}
		v.Valid = false
		actor := ""
		for _, a := range p.Sigs {
			actor = a
		}
		l.note("ZTE.SoftDeleteAttribution", actor, map[string]any{
			"record_id": rid, "valid": false, "reason": str(body["reason"]),
		})
		return map[string]any{"record_id": rid}, ""
	}
	return nil, "apply_failed"
}

func (l *ledger) freeze(cutoff string) {
	l.cutoff = cutoff
	l.frozen = map[string]*voter{}
	for id, v := range l.voters {
		cp := *v
		l.frozen[id] = &cp
	}
}

func str(v any) string {
	if v == nil {
		return ""
	}
	s, _ := v.(string)
	return s
}

func (l *ledger) freq(field func(*voter) string) []map[string]any {
	counts := map[string]int{}
	for _, v := range l.voters {
		if !v.Valid {
			continue
		}
		counts[field(v)]++
	}
	keys := make([]string, 0, len(counts))
	for k := range counts {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	out := make([]map[string]any, 0, len(keys))
	for _, k := range keys {
		out = append(out, map[string]any{"name": k, "count": counts[k]})
	}
	return out
}
