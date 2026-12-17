package main

import (
	"crypto/sha256"
	"fmt"
	"net/http"
)

func bindSHA(coupon, printed string) string {
	h := sha256.New()
	h.Write([]byte("ZTE.CanaryBind\n"))
	h.Write([]byte(coupon))
	h.Write([]byte(printed))
	return fmt.Sprintf("%x", h.Sum(nil))
}

func couponSHA(coupon string) string {
	h := sha256.New()
	h.Write([]byte("ZTE.CanaryCoupon\n"))
	h.Write([]byte(coupon))
	return fmt.Sprintf("%x", h.Sum(nil))
}

func (s *server) loadCanary(w http.ResponseWriter, body map[string]any, idem string) {
	precinct := str(body["precinct_id"])
	hour := str(body["hour_window_start"])
	slips, _ := body["slip_ids"].([]any)
	if precinct == "" || hour == "" {
		errJSON(w, http.StatusBadRequest, "missing_field", "body.precinct_id and hour_window_start required")
		return
	}
	if len(slips) == 0 {
		errJSON(w, http.StatusBadRequest, "missing_field", "body.slip_ids must be a non-empty list")
		return
	}
	key := precinct + "|" + hour
	if s.ledger.envelopes[key] != nil {
		errJSON(w, http.StatusConflict, "envelope_exists", "this hour is already stuffed; unused slips do not carry")
		return
	}
	ids := []string{}
	for _, x := range slips {
		ids = append(ids, str(x))
		s.ledger.slips[str(x)+"|"+key] = false
	}
	n := len(ids)
	s.ledger.envelopes[key] = &canaryEnv{precinct: precinct, hour: hour, stuffed: n, remaining: n, slipIDs: ids}
	tx := uuidv7()
	out := map[string]any{"accepted": true, "ledger_tx_id": tx, "stuffed": n, "remaining": n}
	if idem != "" {
		s.ledger.idem[idem] = out
	}
	writeJSON(w, http.StatusOK, out)
}

func (s *server) claimCanary(w http.ResponseWriter, body map[string]any, idem string) {
	precinct := str(body["precinct_id"])
	hour := str(body["hour_window_start"])
	slip := str(body["slip_id"])
	coupon := str(body["coupon_c"])
	printed := str(body["printed_code"])
	if precinct == "" || hour == "" || slip == "" || coupon == "" || printed == "" {
		errJSON(w, http.StatusBadRequest, "missing_field", "coupon_c, printed_code, slip_id, precinct_id, hour_window_start required")
		return
	}
	key := precinct + "|" + hour
	env := s.ledger.envelopes[key]
	if env == nil {
		errJSON(w, http.StatusConflict, "no_envelope", "LoadCanaryEnvelope first")
		return
	}
	if env.remaining < 1 {
		errJSON(w, http.StatusConflict, "envelope_empty", "this hour is done")
		return
	}
	sk := slip + "|" + key
	used, ok := s.ledger.slips[sk]
	if !ok {
		errJSON(w, http.StatusConflict, "bad_slip", "slip is not in this hour's envelope")
		return
	}
	if used {
		errJSON(w, http.StatusConflict, "slip_used", "that slip is already claimed")
		return
	}
	csha := couponSHA(coupon)
	bind := bindSHA(coupon, printed)
	for _, c := range s.ledger.claims {
		if str(c["coupon_sha256"]) == csha || str(c["bind_sha256"]) == bind {
			errJSON(w, http.StatusConflict, "coupon_spent", "C is single-use")
			return
		}
	}
	cid := uuidv7()
	s.ledger.slips[sk] = true
	env.remaining--
	s.ledger.claims[cid] = map[string]any{
		"id": cid, "bind_sha256": bind, "coupon_sha256": csha, "claimed_at": utcNow(),
	}
	out := map[string]any{"accepted": true, "ledger_tx_id": cid, "claim_id": cid, "bind_sha256": bind}
	if idem != "" {
		s.ledger.idem[idem] = out
	}
	writeJSON(w, http.StatusOK, out)
}
