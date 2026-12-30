// 7.2 SLOs, incidents and postmortems
// Program "burnmath" in Go, from the Brainy Bytes System Design subject.
// Run it with go run burnmath.go.

// Where 14.4 comes from, and how long each rule needs. All times are in hours.
package main

import "fmt"

const (
	month  = 30 * 24
	budget = 0.001 // the goal is 99.9 percent
)

type rule struct {
	kind   string
	window float64
	share  float64 // how much of the budget may be used in this window
}

func (r rule) rate() float64 {
	return r.share * month / r.window
}

// firstAlarm says which rule rings first at this burn rate.
func firstAlarm(rules []rule, burn float64) string {
	alarm, first := "never, and that is right", 0.0
	for _, r := range rules {
		after := r.window * r.rate() / burn
		if burn >= r.rate() && (first == 0 || after < first) {
			first = after
			alarm = fmt.Sprintf("%s after %6.1f min", r.kind, after*60)
		}
	}
	return alarm
}

func main() {
	rules := []rule{{"page", 1, 0.02}, {"page", 6, 0.05}, {"ticket", 72, 0.10}}
	for _, r := range rules {
		fmt.Printf("%-6s %3.0f%% of the budget in %2.0f h: burn rate %4.1f, error rate %.2f%%\n",
			r.kind, 100*r.share, r.window, r.rate(), 100*r.rate()*budget)
	}

	fmt.Println("errors   burn   empty after   first alarm")
	for _, errors := range []float64{1.0, 0.1, 0.02, 0.01, 0.003, 0.0005} {
		burn := errors / budget
		empty := month / burn
		fmt.Printf("%5.2f%%  %5.1f   %7.1f h    %s\n", 100*errors, burn, empty, firstAlarm(rules, burn))
	}
}
