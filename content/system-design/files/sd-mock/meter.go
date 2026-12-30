// 8.16 Mock interviews and the final exam
// Program "meter" in Go, from the Brainy Bytes System Design subject.
// Run it with go run meter.go.

// Usage of one customer in March, as it reaches the billing system. Each report has its own id.
package main

import (
	"fmt"
	"strconv"
)

type report struct {
	id    string
	used  int // day of use
	calls int
	came  int // day of arrival, and day 32 is the 1st of April
}

var reports = []report{
	{"a1", 3, 4000, 3}, {"a2", 9, 2500, 9}, {"a2", 9, 2500, 9}, // a2 is sent twice after a timeout
	{"a3", 17, 6000, 17}, {"a4", 30, 1500, 32}, // a4 was stuck for two days
	{"a5", 31, 3000, 31}, {"a6", 12, 800, 41}, {"a5", 31, 3000, 33}, // a6 comes from a server that was down
}

const (
	price = 2 // euros for 1,000 calls
	truth = 4000 + 2500 + 6000 + 1500 + 3000 + 800
)

func bill(reports []report, closes int, byID bool) (march, later int) {
	seen := map[string]bool{}
	for _, r := range reports {
		if byID && seen[r.id] {
			continue
		}
		seen[r.id] = true
		if r.came <= closes {
			march += r.calls
		} else {
			later += r.calls
		}
	}
	return march, later
}

func euros(calls int) float64 { return float64(calls*price) / 1000 }

// show puts a comma before the last three digits.
func show(n int) string {
	if n < 1000 {
		return strconv.Itoa(n)
	}
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	rules := []struct {
		name   string
		closes int
		byID   bool
	}{{"count each report", 31, false}, {"count each id once", 31, true}, {"and wait three days", 34, true}}
	for _, rule := range rules {
		march, later := bill(reports, rule.closes, rule.byID)
		fmt.Printf("%-20s March %6s calls, %5.2f euros, after closing %5s, together %6s\n",
			rule.name, show(march), euros(march), show(later), show(march+later))
	}
	fmt.Printf("%-20s       %6s calls, %5.2f euros\n", "really used", show(truth), euros(truth))
}
