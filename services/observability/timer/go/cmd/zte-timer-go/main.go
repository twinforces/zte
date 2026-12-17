package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"

	timer "zte-timer"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: zte-timer-go quantile <q> <v1,v2,...> | ewma <marks> | meter <path> <method> | error-rate <errors> <entries> | actor <id>")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "quantile":
		q, _ := strconv.ParseFloat(os.Args[2], 64)
		parts := strings.Split(os.Args[3], ",")
		vals := make([]int, 0, len(parts))
		for _, p := range parts {
			n, _ := strconv.Atoi(p)
			vals = append(vals, n)
		}
		fmt.Printf("%g\n", timer.InterpolatedQuantile(vals, q))
	case "ewma":
		n, _ := strconv.Atoi(os.Args[2])
		m := timer.NewMeter()
		m.Mark(n)
		m.Tick()
		fmt.Printf("%g\n", m.M1())
	case "meter":
		fmt.Println(timer.MeterName(os.Args[2], os.Args[3]))
	case "error-rate":
		errN, _ := strconv.Atoi(os.Args[2])
		ent, _ := strconv.Atoi(os.Args[3])
		fmt.Printf("%g\n", timer.ErrorRate(errN, ent))
	case "actor":
		fmt.Println(timer.SanitizeActor(os.Args[2]))
	default:
		os.Exit(2)
	}
}
