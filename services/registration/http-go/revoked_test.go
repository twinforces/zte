package main

import "testing"

func TestRevokedMissIsNo(t *testing.T) {
	c := revokedCache{ids: map[string]struct{}{"stolen": {}}}
	if !c.has("stolen") {
		t.Fatal("stolen")
	}
	if c.has("gov") {
		t.Fatal("gov")
	}
}

func TestSeatForUsesRevokedSet(t *testing.T) {
	l := newLedger()
	if l.seatFor("gov") == "" {
		t.Fatal("live gov")
	}
	l.keys["gov"].Valid = false
	l.revoked.remember("gov")
	if l.seatFor("gov") != "" {
		t.Fatal("revoked gov still a seat")
	}
}
