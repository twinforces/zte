package main

import (
	"encoding/json"
	"net/http"
	"strings"
)

var hardDelete = map[string]struct{}{
	"HardDelete": {}, "HardDeleteVoter": {}, "PurgeVoter": {}, "EraseVoter": {},
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	_ = enc.Encode(v)
}

func errJSON(w http.ResponseWriter, status int, code, message string) {
	writeJSON(w, status, map[string]any{"@type": "ZTE.Error", "code": code, "message": message})
}

func xmlForbidden(w http.ResponseWriter, r *http.Request) bool {
	if strings.Contains(strings.ToLower(r.Header.Get("Content-Type")), "xml") {
		errJSON(w, http.StatusBadRequest, "xml_forbidden", "XML is not on the ZTE wire")
		return true
	}
	return false
}
