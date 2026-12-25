package main

import (
	"bytes"
	"image"
	"image/png"
	"math"
)

const (
	letterW = 2550
	letterH = 3300
	fillInset = 6
	emptyWhite = 255
)

func luma8(img image.Image, x, y int) uint8 {
	b := img.Bounds()
	if x < b.Min.X || y < b.Min.Y || x >= b.Max.X || y >= b.Max.Y {
		return emptyWhite
	}
	r, g, bl, _ := img.At(x, y).RGBA()
	return uint8((299*r + 587*g + 114*bl) / 1000 / 257)
}

func pageImage(img image.Image, page int) (image.Image, int) {
	b := img.Bounds()
	w, h := b.Dx(), b.Dy()
	if w == letterW && h%letterH == 0 && h >= letterH {
		n := h / letterH
		if page < 1 {
			page = 1
		}
		if page > n {
			page = n
		}
		y0 := b.Min.Y + (page-1)*letterH
		return img, y0
	}
	return img, b.Min.Y
}

func insideInsetEllipse(px, py, w, h int) bool {
	x0, y0 := float64(fillInset), float64(fillInset)
	x1, y1 := float64(w-1-fillInset), float64(h-1-fillInset)
	rx := (x1 - x0) / 2
	ry := (y1 - y0) / 2
	if rx <= 0 || ry <= 0 {
		return false
	}
	cx := (x0 + x1) / 2
	cy := (y0 + y1) / 2
	nx := (float64(px) + 0.5 - cx) / rx
	ny := (float64(py) + 0.5 - cy) / ry
	return nx*nx+ny*ny <= 1
}

func regionFill(img image.Image, yOff int, region map[string]any) float64 {
	x := fillInt(region["x"])
	y := fillInt(region["y"])
	w := fillInt(region["width"])
	h := fillInt(region["height"])
	if w < 2 || h < 2 {
		return 0
	}
	area, ink := 0, 0
	for py := 0; py < h; py++ {
		for px := 0; px < w; px++ {
			if !insideInsetEllipse(px, py, w, h) {
				continue
			}
			area++
			sp := luma8(img, x+px, yOff+y+py)
			if sp < emptyWhite-24 || sp < 96 {
				ink++
			}
		}
	}
	if area == 0 {
		return 0
	}
	return math.Round(float64(ink)/float64(area)*10000) / 10000
}

func optionFills(pngBytes []byte, book map[string]any) map[string]float64 {
	out := map[string]float64{}
	img, err := png.Decode(bytes.NewReader(pngBytes))
	if err != nil || book == nil {
		return out
	}
	faces, _ := book["faces"].([]any)
	for _, raw := range faces {
		face, _ := raw.(map[string]any)
		if face == nil {
			continue
		}
		page := fillInt(face["page"])
		if page < 1 {
			page = 1
		}
		pageIm, yOff := pageImage(img, page)
		regions, _ := face["selection_regions"].([]any)
		for _, rr := range regions {
			region, _ := rr.(map[string]any)
			if region == nil {
				continue
			}
			oid := asString(region["option_id"], "")
			if oid == "" {
				continue
			}
			out[oid] = regionFill(pageIm, yOff, region)
		}
	}
	return out
}

func optionRows(book map[string]any) []map[string]any {
	rows := []map[string]any{}
	seen := map[string]struct{}{}
	faces, _ := book["faces"].([]any)
	for _, raw := range faces {
		face, _ := raw.(map[string]any)
		if face == nil {
			continue
		}
		regions, _ := face["selection_regions"].([]any)
		for _, rr := range regions {
			region, _ := rr.(map[string]any)
			if region == nil {
				continue
			}
			oid := asString(region["option_id"], "")
			if oid == "" {
				continue
			}
			if _, ok := seen[oid]; ok {
				continue
			}
			seen[oid] = struct{}{}
			rows = append(rows, map[string]any{
				"option_id":  oid,
				"contest_id": asString(region["contest_id"], ""),
			})
		}
	}
	return rows
}

func voteForMap(book map[string]any, override map[string]int) map[string]int {
	vf := map[string]int{}
	for _, row := range optionRows(book) {
		cid := asString(row["contest_id"], "")
		if cid != "" {
			if _, ok := vf[cid]; !ok {
				vf[cid] = 1
			}
		}
	}
	faces, _ := book["faces"].([]any)
	for _, raw := range faces {
		face, _ := raw.(map[string]any)
		if face == nil {
			continue
		}
		boxes, _ := face["contest_boxes"].([]any)
		for _, bb := range boxes {
			box, _ := bb.(map[string]any)
			if box == nil {
				continue
			}
			cid := asString(box["contest_id"], "")
			if cid != "" {
				if _, ok := vf[cid]; !ok {
					vf[cid] = 1
				}
			}
		}
	}
	for k, n := range override {
		if k != "" {
			vf[k] = n
		}
	}
	return vf
}

func voteVariationMap(book map[string]any) map[string]string {
	vv := map[string]string{}
	faces, _ := book["faces"].([]any)
	for _, raw := range faces {
		face, _ := raw.(map[string]any)
		if face == nil {
			continue
		}
		boxes, _ := face["contest_boxes"].([]any)
		for _, bb := range boxes {
			box, _ := bb.(map[string]any)
			if box == nil {
				continue
			}
			cid := asString(box["contest_id"], "")
			if cid == "" {
				continue
			}
			kind := asString(box["VoteVariation"], "n-of-m")
			if kind == "" {
				kind = "n-of-m"
			}
			if _, ok := vv[cid]; !ok {
				vv[cid] = kind
			}
		}
	}
	return vv
}

func fillInt(v any) int {
	switch t := v.(type) {
	case int:
		return t
	case int64:
		return int(t)
	case float64:
		return int(t)
	default:
		return 0
	}
}

func asVoteFor(v any) map[string]int {
	out := map[string]int{}
	m, ok := v.(map[string]any)
	if !ok {
		return out
	}
	for k, n := range m {
		out[k] = fillInt(n)
	}
	return out
}

func asFloat(v any, fallback float64) float64 {
	switch t := v.(type) {
	case float64:
		return t
	case int:
		return float64(t)
	default:
		return fallback
	}
}
