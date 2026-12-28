// 7.7 Compute, autoscaling and cost
// Assignment: Find the crossing point. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-cross.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

// crossing also says whether there is such a number. Go has no default values, so the tests always pass minimum.
func crossing(costPerMillion, containerMonth, atOnce, seconds float64, minimum int) (rate int, found bool) {
	for rate := 1; rate <= 10_000; rate++ {
		function := float64(rate) * 3600 * 730 / 1e6 * costPerMillion
		count := max(minimum, int(math.Ceil(float64(rate)*seconds/atOnce)))
		if float64(count)*containerMonth < function {
			return rate, true
		}
	}
	return 0, false
}

// orNil makes one value of the two results, so that a test can compare it.
func orNil(rate int, found bool) any {
	if !found {
		return nil
	}
	return rate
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
	bbCheck("orNil(crossing(1.87, 36.04, 20, 0.1, 2))", "15", func() any {
		return orNil(crossing(1.87, 36.04, 20, 0.1, 2))
	})
	bbCheck("orNil(crossing(16.87, 36.04, 20, 1.0, 2))", "2", func() any {
		return orNil(crossing(16.87, 36.04, 20, 1.0, 2))
	})
	bbCheck("orNil(crossing(1.87, 36.04, 20, 0.1, 6))", "45", func() any {
		return orNil(crossing(1.87, 36.04, 20, 0.1, 6))
	})
	bbCheck("orNil(crossing(0.10, 36.04, 1, 0.1, 2))", "null", func() any {
		return orNil(crossing(0.10, 36.04, 1, 0.1, 2))
	})
}
