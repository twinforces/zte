package main

import "testing"

func TestScopeSubset(t *testing.T) {
	if !scopeSubset("springfield", "*") {
		t.Fatal("star parent")
	}
	if !scopeSubset("springfield", "springfield,oakridge") {
		t.Fatal("listed child")
	}
	if scopeSubset("*", "springfield") {
		t.Fatal("child star")
	}
	if scopeSubset("oakridge", "springfield") {
		t.Fatal("other precinct")
	}
}
