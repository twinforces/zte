// Second CounterDriver slice: occupancy PNG → ZTE.WireBallot (Go).
// Mark classification lives here. Not the C++ inner-half count, not Python subtract.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"image"
	"image/png"
	"os"
	"sort"
)

type region struct {
	OptionID string `json:"option_id"`
	X        int    `json:"x"`
	Y        int    `json:"y"`
	Width    int    `json:"width"`
	Height   int    `json:"height"`
}

type geometry struct {
	Regions []region `json:"regions"`
}

type mark struct {
	OptionID string `json:"option_id"`
	State    string `json:"state"`
}

type wireBallot struct {
	Type     string `json:"@type"`
	BallotID string `json:"ballot_id"`
	Marks    []mark `json:"marks"`
}

func luma8(img image.Image, x, y int) uint8 {
	b := img.Bounds()
	if x < b.Min.X || y < b.Min.Y || x >= b.Max.X || y >= b.Max.Y {
		return 255
	}
	r, g, bl, _ := img.At(x, y).RGBA()
	return uint8((299*r + 587*g + 114*bl) / 1000 / 257)
}

// meanDarkness: average (255-luma)/255 inside ellipse scaled to 0.6 of
// published radii. C++ counted luma<128 inside radius 0.5. Python subtracted
// the empty style page. This copy does neither.
func meanDarkness(img image.Image, r region) float64 {
	if r.Width < 2 || r.Height < 2 {
		return 0
	}
	cx := float64(r.X) + float64(r.Width)/2
	cy := float64(r.Y) + float64(r.Height)/2
	rx := float64(r.Width) / 2
	ry := float64(r.Height) / 2
	var sum float64
	var n int
	b := img.Bounds()
	x0 := max(r.X, b.Min.X)
	y0 := max(r.Y, b.Min.Y)
	x1 := min(r.X+r.Width, b.Max.X)
	y1 := min(r.Y+r.Height, b.Max.Y)
	for y := y0; y < y1; y++ {
		for x := x0; x < x1; x++ {
			nx := (float64(x) + 0.5 - cx) / rx
			ny := (float64(y) + 0.5 - cy) / ry
			if nx*nx+ny*ny > 0.36 {
				continue
			}
			d := (255.0 - float64(luma8(img, x, y))) / 255.0
			sum += d
			n++
		}
	}
	if n == 0 {
		return 0
	}
	return sum / float64(n)
}

func main() {
	pngPath := flag.String("png", "", "occupancy PNG")
	geoPath := flag.String("geometry", "", "selection-region JSON")
	ballotID := flag.String("ballot-id", "", "printed U")
	threshold := flag.Float64("threshold", 0.10, "mark_fill_threshold")
	flag.Parse()
	if *pngPath == "" || *geoPath == "" || *ballotID == "" {
		fmt.Fprintln(os.Stderr, "usage: zte-counter-go --png FILE --geometry FILE --ballot-id ID [--threshold 0.10]")
		os.Exit(2)
	}
	f, err := os.Open(*pngPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	img, err := png.Decode(f)
	_ = f.Close()
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	raw, err := os.ReadFile(*geoPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	var geo geometry
	if err := json.Unmarshal(raw, &geo); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if len(geo.Regions) == 0 {
		fmt.Fprintln(os.Stderr, "no selection regions")
		os.Exit(1)
	}
	out := wireBallot{Type: "ZTE.WireBallot", BallotID: *ballotID}
	for _, r := range geo.Regions {
		state := "no_mark"
		if meanDarkness(img, r) >= *threshold {
			state = "mark"
		}
		out.Marks = append(out.Marks, mark{OptionID: r.OptionID, State: state})
	}
	sort.Slice(out.Marks, func(i, j int) bool {
		return out.Marks[i].OptionID < out.Marks[j].OptionID
	})
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
