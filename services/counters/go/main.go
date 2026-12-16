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
	OptionID  string `json:"option_id"`
	ContestID string `json:"contest_id"`
	X         int    `json:"x"`
	Y         int    `json:"y"`
	Width     int    `json:"width"`
	Height    int    `json:"height"`
}

type geometry struct {
	VoteFor map[string]int `json:"vote_for"`
	Regions []region       `json:"regions"`
}

type fill struct {
	optionID  string
	contestID string
	frac      float64
}

// Vote-for-1: highest mean-darkness above threshold; tie epsilon is half the knob.
// Missing vote_for or vote-for-N: occupancy bits. Not the C++ inner-half count.
func contestStates(fills []fill, voteFor map[string]int, threshold float64) map[string]string {
	states := map[string]string{}
	groups := map[string][]fill{}
	for _, f := range fills {
		states[f.optionID] = "no_mark"
		groups[f.contestID] = append(groups[f.contestID], f)
	}
	eps := 0.5 * threshold
	for cid, rows := range groups {
		vf, ok := voteFor[cid]
		above := []fill{}
		for _, f := range rows {
			if f.frac >= threshold {
				above = append(above, f)
			}
		}
		if !ok || vf != 1 {
			for _, f := range above {
				states[f.optionID] = "mark"
			}
			continue
		}
		if len(above) == 0 {
			continue
		}
		top := above[0].frac
		for _, f := range above {
			if f.frac > top {
				top = f.frac
			}
		}
		tied := []fill{}
		for _, f := range above {
			if (top - f.frac) < eps {
				tied = append(tied, f)
			}
		}
		if len(tied) > 1 {
			for _, f := range tied {
				states[f.optionID] = "mark"
			}
		} else {
			states[tied[0].optionID] = "mark"
		}
	}
	return states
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
	fills := make([]fill, 0, len(geo.Regions))
	for _, r := range geo.Regions {
		fills = append(fills, fill{r.OptionID, r.ContestID, meanDarkness(img, r)})
	}
	states := contestStates(fills, geo.VoteFor, *threshold)
	out := wireBallot{Type: "ZTE.WireBallot", BallotID: *ballotID}
	for _, f := range fills {
		out.Marks = append(out.Marks, mark{OptionID: f.optionID, State: states[f.optionID]})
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
