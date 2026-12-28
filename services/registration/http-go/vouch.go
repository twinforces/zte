package main

import (
	"strings"
)

type vouchError struct {
	Code    string
	Message string
}

type vouchResult struct {
	KeyID           string
	Role            string
	Scope           string
	Email           string
	VouchedBy       string
	MayEnroll       []string
	MayEnrollSet    bool
	MayCommands     []string
	MayCommandsSet  bool
}

func parseNames(raw any) (names []string, set bool) {
	if raw == nil {
		return nil, false
	}
	switch v := raw.(type) {
	case []any:
		for _, x := range v {
			t := strings.TrimSpace(str(x))
			if t != "" {
				names = append(names, t)
			}
		}
		return names, true
	case []string:
		for _, x := range v {
			t := strings.TrimSpace(x)
			if t != "" {
				names = append(names, t)
			}
		}
		return names, true
	default:
		text := strings.TrimSpace(str(raw))
		if text == "" {
			return nil, false
		}
		for _, p := range strings.Split(text, ",") {
			p = strings.TrimSpace(p)
			if p != "" {
				names = append(names, p)
			}
		}
		return names, true
	}
}

func joinNames(names []string, set bool) any {
	if !set {
		return nil
	}
	return strings.Join(names, ",")
}

func joinNamesPtr(names []string, set bool) *string {
	if !set {
		return nil
	}
	s := strings.Join(names, ",")
	return &s
}

func parseScope(raw string) string {
	text := strings.TrimSpace(raw)
	if text == "" {
		return "*"
	}
	return text
}

func scopeSubset(child, parent string) bool {
	c := parseScope(child)
	p := parseScope(parent)
	if p == "*" {
		return true
	}
	if c == "*" {
		return false
	}
	allowed := map[string]bool{}
	for _, x := range strings.Split(p, ",") {
		x = strings.TrimSpace(x)
		if x != "" {
			allowed[x] = true
		}
	}
	need := 0
	for _, x := range strings.Split(c, ",") {
		x = strings.TrimSpace(x)
		if x == "" {
			continue
		}
		need++
		if !allowed[x] {
			return false
		}
	}
	return need > 0
}

func effectiveCommands(role string, mayCommands []string, set bool) map[string]bool {
	ceiling := commandsCeiling(role)
	if !set {
		return ceiling
	}
	out := map[string]bool{}
	for _, n := range mayCommands {
		if ceiling[n] {
			out[n] = true
		}
	}
	return out
}

func isGovRoot(row map[string]any) bool {
	if row == nil {
		return false
	}
	valid, _ := row["valid"].(bool)
	return str(row["seat_id"]) == "gov" && strings.TrimSpace(str(row["vouched_by"])) == "" && valid
}

func enrollRolesFor(row map[string]any) map[string]bool {
	out := map[string]bool{}
	if row == nil {
		return out
	}
	valid, _ := row["valid"].(bool)
	if !valid {
		return out
	}
	granted, set := parseNames(row["may_enroll"])
	if !set {
		if isGovRoot(row) {
			for _, r := range matrixRoles() {
				out[r] = true
			}
		}
		return out
	}
	for _, r := range granted {
		out[r] = true
	}
	return out
}

func checkVouch(actor map[string]any, body map[string]any) (*vouchResult, *vouchError) {
	if actor == nil {
		return nil, &vouchError{"unknown_actor", "actor_key_id is not an enrolled seat"}
	}
	valid, _ := actor["valid"].(bool)
	if !valid {
		return nil, &vouchError{"unknown_actor", "actor_key_id is not an enrolled seat"}
	}
	childID := strings.TrimSpace(str(body["key_id"]))
	if childID == "" {
		return nil, &vouchError{"missing_field", "body.key_id required"}
	}
	role := strings.TrimSpace(str(body["role"]))
	if role == "" {
		role = "official"
	}
	scope := parseScope(str(body["precinct_scope"]))
	mayEnroll, enrollSet := parseNames(body["may_enroll"])
	mayCommands, cmdSet := parseNames(body["may_commands"])
	allowed := enrollRolesFor(actor)
	if !allowed[role] {
		return nil, &vouchError{"cannot_enroll", "actor cannot vouch for role " + role}
	}
	if !scopeSubset(scope, str(actor["precinct_scope"])) {
		return nil, &vouchError{"scope_widen", "child precinct_scope must be a subset of the voucher"}
	}
	actorCmds, actorCmdSet := parseNames(actor["may_commands"])
	actorSet := effectiveCommands(str(actor["role"]), actorCmds, actorCmdSet)
	childCeiling := commandsCeiling(role)
	if cmdSet {
		for _, n := range mayCommands {
			if !actorSet[n] || !childCeiling[n] {
				return nil, &vouchError{"command_widen", "may_commands must be a subset of voucher and role ceiling"}
			}
		}
	}
	if enrollSet {
		actorEnroll := enrollRolesFor(actor)
		for _, r := range mayEnroll {
			if !actorEnroll[r] {
				return nil, &vouchError{"enroll_widen", "may_enroll must be a subset of the voucher's may_enroll"}
			}
		}
		for _, r := range mayEnroll {
			if r == "official" && !isGovRoot(actor) {
				return nil, &vouchError{"enroll_widen", "only the government root may delegate official enroll"}
			}
		}
	}
	return &vouchResult{
		KeyID:          childID,
		Role:           role,
		Scope:          scope,
		Email:          strings.TrimSpace(str(body["email"])),
		VouchedBy:      str(actor["key_id"]),
		MayEnroll:      mayEnroll,
		MayEnrollSet:   enrollSet,
		MayCommands:    mayCommands,
		MayCommandsSet: cmdSet,
	}, nil
}

func commandGranted(row map[string]any, command string) bool {
	if row == nil {
		return false
	}
	valid, _ := row["valid"].(bool)
	if !valid {
		return false
	}
	cmds, set := parseNames(row["may_commands"])
	return effectiveCommands(str(row["role"]), cmds, set)[command]
}

func (k *hwKey) asMap(id string) map[string]any {
	if k == nil {
		return nil
	}
	var mayE, mayC, vb any
	if k.MayEnroll != nil {
		mayE = *k.MayEnroll
	}
	if k.MayCommands != nil {
		mayC = *k.MayCommands
	}
	if k.VouchedBy != "" {
		vb = k.VouchedBy
	}
	return map[string]any{
		"key_id":         id,
		"seat_id":        k.Seat,
		"valid":          k.Valid,
		"precinct_scope": k.Scope,
		"email":          k.Email,
		"role":           k.Role,
		"vouched_by":     vb,
		"may_enroll":     mayE,
		"may_commands":   mayC,
	}
}

func (k *hwKey) queryMap(id string) map[string]any {
	m := k.asMap(id)
	m["@type"] = "ZTE.HardwareKey"
	return m
}
