// 7.2 SLOs, incidents and postmortems
// Assignment: Does it ring?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ring.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// The tests build their slices with this: n minutes with the share a, then m minutes with the share b.
func minutes(n int, a float64, m int, b float64) []float64 {
	var all []float64
	for i := 0; i < n+m; i++ {
		if i < n {
			all = append(all, a)
		} else {
			all = append(all, b)
		}
	}
	return all
}

func rings(errors []float64, slo float64, long, short int, limit float64) bool {
	budget := 1 - slo
	burn := func(window int) float64 {
		sum := 0.0
		for _, share := range errors[max(0, len(errors)-window):] {
			sum += share
		}
		return sum / float64(window) / budget
	}
	return burn(long) >= limit-1e-9 && burn(short) >= limit-1e-9
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("rings(minutes(50, 0, 10, 1), 0.999, 60, 5, 14.4)", "true", func() any {
		return rings(minutes(50, 0, 10, 1), 0.999, 60, 5, 14.4)
	})
	bbCheck("rings(minutes(10, 1, 5, 0), 0.999, 60, 5, 14.4)", "false", func() any {
		return rings(minutes(10, 1, 5, 0), 0.999, 60, 5, 14.4)
	})
	bbCheck("rings(minutes(30, 0.02, 0, 0), 0.999, 60, 5, 14.4)", "false", func() any {
		return rings(minutes(30, 0.02, 0, 0), 0.999, 60, 5, 14.4)
	})
	bbCheck("rings(minutes(44, 0.02, 0, 0), 0.999, 60, 5, 14.4)", "true", func() any {
		return rings(minutes(44, 0.02, 0, 0), 0.999, 60, 5, 14.4)
	})
	bbCheck("rings(minutes(60, 0.02, 0, 0), 0.99, 60, 5, 14.4)", "false", func() any {
		return rings(minutes(60, 0.02, 0, 0), 0.99, 60, 5, 14.4)
	})
}
