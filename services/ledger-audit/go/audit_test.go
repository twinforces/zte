package main

import "testing"

func TestNoDrift(t *testing.T) {
	j := Journal{Commands: []Fact{{Key: "voter/a", ValueSHA256: "aa", Command: "SetVoterStatus"}}}
	s := Store{Keys: map[string]string{"voter/a": "aa"}}
	r := Diff(j, s)
	if r.Drifted || r.Type != "ZTE.StoreDrift" {
		t.Fatalf("%+v", r)
	}
}

func TestUncommanded(t *testing.T) {
	j := Journal{}
	s := Store{Keys: map[string]string{"voter/ghost": "bb"}}
	r := Diff(j, s)
	if !r.Drifted || r.Drifts[0].Kind != "uncommanded" {
		t.Fatalf("%+v", r)
	}
}

func TestMismatch(t *testing.T) {
	j := Journal{Commands: []Fact{{Key: "voter/a", ValueSHA256: "aa"}}}
	s := Store{Keys: map[string]string{"voter/a": "zz"}}
	r := Diff(j, s)
	if !r.Drifted || r.Drifts[0].Kind != "mismatch" {
		t.Fatalf("%+v", r)
	}
}

func TestLastWriteWins(t *testing.T) {
	j := Journal{Commands: []Fact{
		{Key: "voter/a", ValueSHA256: "old"},
		{Key: "voter/a", ValueSHA256: "new"},
	}}
	s := Store{Keys: map[string]string{"voter/a": "new"}}
	r := Diff(j, s)
	if r.Drifted {
		t.Fatalf("%+v", r)
	}
}
