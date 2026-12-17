package main

import (
	"bytes"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"image"
	"image/png"
	"strings"
	"time"
)

func uuidv7Count() string {
	var b [16]byte
	_, _ = rand.Read(b[:])
	ms := time.Now().UnixMilli()
	b[0] = byte(ms >> 40)
	b[1] = byte(ms >> 32)
	b[2] = byte(ms >> 24)
	b[3] = byte(ms >> 16)
	b[4] = byte(ms >> 8)
	b[5] = byte(ms)
	b[6] = (b[6] & 0x0F) | 0x70
	b[8] = (b[8] & 0x3F) | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", b[0:4], b[4:6], b[6:8], b[8:10], b[10:])
}

func cropWriteIns(book map[string]any, wire map[string]any, pngBytes []byte) ([]map[string]any, map[string][]byte, error) {
	occupied := map[string]struct{}{}
	marks, _ := wire["marks"].([]any)
	for _, m := range marks {
		mm, _ := m.(map[string]any)
		if strVal(mm["state"]) == "mark" && strVal(mm["option_id"]) != "" {
			occupied[strVal(mm["option_id"])] = struct{}{}
		}
	}
	img, err := png.Decode(bytes.NewReader(pngBytes))
	if err != nil {
		return nil, nil, err
	}
	const pageH = 3300
	listed := []map[string]any{}
	blobs := map[string][]byte{}
	faces, _ := book["faces"].([]any)
	for _, f := range faces {
		face, _ := f.(map[string]any)
		page := 1
		if p, ok := asIntAny(face["page"]); ok && p > 0 {
			page = p
		}
		yOff := (page - 1) * pageH
		boxes, _ := face["write_in_boxes"].([]any)
		for _, b := range boxes {
			box, _ := b.(map[string]any)
			oid := strVal(box["option_id"])
			if _, ok := occupied[oid]; !ok {
				continue
			}
			x, _ := asIntAny(box["x"])
			y, _ := asIntAny(box["y"])
			w, _ := asIntAny(box["width"])
			h, _ := asIntAny(box["height"])
			y += yOff
			crop := cropRect(img, x, y, w, h)
			var buf bytes.Buffer
			if err := png.Encode(&buf, crop); err != nil {
				return nil, nil, err
			}
			cid := uuidv7Count()
			rec := map[string]any{
				"@type": "ZTE.WriteInCrop", "id": cid,
				"ballot_id": strVal(wire["ballot_id"]),
				"contest_id": strVal(box["contest_id"]),
				"option_id": oid, "width": w, "height": h,
			}
			listed = append(listed, rec)
			blobs[cid] = buf.Bytes()
		}
	}
	return listed, blobs, nil
}

func cropRect(img image.Image, x, y, w, h int) image.Image {
	b := img.Bounds()
	r := image.Rect(x, y, x+w, y+h).Intersect(b)
	out := image.NewRGBA(image.Rect(0, 0, r.Dx(), r.Dy()))
	for yy := r.Min.Y; yy < r.Max.Y; yy++ {
		for xx := r.Min.X; xx < r.Max.X; xx++ {
			out.Set(xx-r.Min.X, yy-r.Min.Y, img.At(xx, yy))
		}
	}
	return out
}

func resolveWriteIn(marks []any, registered []string, cropID, stamp string) (map[string]any, error) {
	if len(marks) < 2 {
		return nil, errStr("write-in marking needs at least two people")
	}
	allowed := map[string]struct{}{"not_on_list": {}}
	for _, r := range registered {
		allowed[r] = struct{}{}
	}
	choices := []string{}
	actors := []any{}
	for _, m := range marks {
		mm, _ := m.(map[string]any)
		ch := strVal(mm["choice"])
		if _, ok := allowed[ch]; !ok {
			return nil, errStr("choice is not on the pre-registered list")
		}
		choices = append(choices, ch)
		actors = append(actors, mm["actor_id"])
	}
	same := true
	for _, c := range choices[1:] {
		if c != choices[0] {
			same = false
			break
		}
	}
	if same {
		return map[string]any{
			"status": "agreed", "choice": choices[0], "crop_id": cropID,
			"decided_at": stamp, "disagreement": nil,
		}, nil
	}
	return map[string]any{
		"status": "disagreed", "choice": nil, "crop_id": cropID, "decided_at": stamp,
		"disagreement": map[string]any{
			"@type": "ZTE.WriteInDisagreement", "crop_id": cropID,
			"actor_ids": actors, "choices": choices,
			"summary": "human write-in marks differ; no silent majority",
			"detected_at": stamp,
		},
	}, nil
}

type strErr string

func (e strErr) Error() string { return string(e) }
func errStr(s string) error    { return strErr(s) }

func strVal(v any) string {
	s, _ := v.(string)
	return s
}

func asIntAny(v any) (int, bool) {
	switch t := v.(type) {
	case float64:
		return int(t), true
	case int:
		return t, true
	case json.Number:
		n, err := t.Int64()
		return int(n), err == nil
	default:
		return 0, false
	}
}

func decodePNG64(b64 string) ([]byte, error) {
	return base64.StdEncoding.DecodeString(strings.TrimSpace(b64))
}

func stringList(v any) []string {
	arr, ok := v.([]any)
	if !ok {
		return nil
	}
	out := make([]string, 0, len(arr))
	for _, x := range arr {
		s, _ := x.(string)
		out = append(out, s)
	}
	return out
}
