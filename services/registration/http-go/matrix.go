package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sync"
)

type endorsementPolicy struct {
	Type               string `json:"@type"`
	M                  int    `json:"m"`
	N                  int    `json:"n"`
	PendingSLASeconds  int    `json:"pending_sla_seconds"`
}

type matrixGroup struct {
	Disposition    string            `json:"disposition"`
	PrecinctScope  bool              `json:"precinct_scope"`
	Default        string            `json:"default"`
	Roles          map[string]string `json:"roles"`
	Commands       []string          `json:"commands"`
}

type legendItem struct {
	Emoji string `json:"emoji"`
	Label string `json:"label"`
}

type commandMatrixFile struct {
	Type         string                 `json:"@type"`
	Policy       endorsementPolicy      `json:"endorsement_policy"`
	Legend       map[string]legendItem  `json:"legend"`
	Roles        []string               `json:"roles"`
	Officialdom  []string               `json:"officialdom"`
	RoleAliases  map[string]string      `json:"role_aliases"`
	RoleOrigin   map[string]string      `json:"role_origin"`
	Groups       map[string]matrixGroup `json:"groups"`
}

var (
	matrixOnce sync.Once
	matrixFile commandMatrixFile
	matrixErr  error
	cmdIndex   map[string]matrixGroup
)

func loadCommandMatrix() commandMatrixFile {
	matrixOnce.Do(func() {
		path, err := findMatrixPath()
		if err != nil {
			matrixErr = err
			return
		}
		raw, err := os.ReadFile(path)
		if err != nil {
			matrixErr = err
			return
		}
		if err := json.Unmarshal(raw, &matrixFile); err != nil {
			matrixErr = err
			return
		}
		cmdIndex = map[string]matrixGroup{}
		for _, g := range matrixFile.Groups {
			for _, name := range g.Commands {
				cmdIndex[name] = g
			}
		}
	})
	return matrixFile
}

func findMatrixPath() (string, error) {
	if p := os.Getenv("ZTE_COMMAND_MATRIX"); p != "" {
		return p, nil
	}
	var starts []string
	if wd, err := os.Getwd(); err == nil {
		starts = append(starts, wd)
	}
	if exe, err := os.Executable(); err == nil {
		starts = append(starts, filepath.Dir(exe))
	}
	seen := map[string]bool{}
	for _, start := range starts {
		for dir := start; dir != "" && !seen[dir]; dir = filepath.Dir(dir) {
			seen[dir] = true
			cand := filepath.Join(dir, "docs", "contracts", "command-matrix.json")
			if _, err := os.Stat(cand); err == nil {
				return cand, nil
			}
			if filepath.Dir(dir) == dir {
				break
			}
		}
	}
	return "", os.ErrNotExist
}

func policyMN() (int, int) {
	m := loadCommandMatrix()
	if matrixErr != nil || m.Policy.M < 1 {
		return 3, 5
	}
	return m.Policy.M, m.Policy.N
}

func normalizeRole(role string) string {
	if role == "" {
		role = "official"
	}
	m := loadCommandMatrix()
	if alias, ok := m.RoleAliases[role]; ok {
		return alias
	}
	return role
}

func inOfficialdom(role string) bool {
	key := normalizeRole(role)
	for _, r := range loadCommandMatrix().Officialdom {
		if r == key {
			return true
		}
	}
	return false
}

func commandDisposition(role, command string) string {
	loadCommandMatrix()
	g, ok := cmdIndex[command]
	if !ok {
		return ""
	}
	key := normalizeRole(role)
	if g.Roles != nil {
		if cell, ok := g.Roles[key]; ok {
			return cell
		}
	}
	if inOfficialdom(key) {
		if g.Default != "" {
			return g.Default
		}
		return "refuse"
	}
	return "refuse"
}

func roleRefused(role, command string) bool {
	return commandDisposition(role, command) == "refuse"
}

func matrixRoles() []string {
	return loadCommandMatrix().Roles
}

func commandsCeiling(role string) map[string]bool {
	loadCommandMatrix()
	out := map[string]bool{}
	for name := range cmdIndex {
		d := commandDisposition(role, name)
		if d != "" && d != "refuse" {
			out[name] = true
		}
	}
	return out
}

func matrixQueryBody() map[string]any {
	m := loadCommandMatrix()
	pol := m.Policy
	if pol.Type == "" {
		pol.Type = "ZTE.EndorsementPolicy"
	}
	cells := map[string]map[string]string{}
	for _, role := range m.Roles {
		for name := range cmdIndex {
			if cells[name] == nil {
				cells[name] = map[string]string{}
			}
			d := commandDisposition(role, name)
			if d == "" {
				d = "refuse"
			}
			cells[name][role] = d
		}
	}
	emoji := map[string]map[string]string{}
	for name, row := range cells {
		emoji[name] = map[string]string{}
		for role, d := range row {
			mark := d
			if item, ok := m.Legend[d]; ok && item.Emoji != "" {
				mark = item.Emoji
			}
			emoji[name][role] = mark
		}
	}
	return map[string]any{
		"@type":              "ZTE.CommandMatrix",
		"endorsement_policy": pol,
		"legend":             m.Legend,
		"roles":              m.Roles,
		"officialdom":        m.Officialdom,
		"role_origin":        m.RoleOrigin,
		"cells":              cells,
		"cells_emoji":        emoji,
	}
}
