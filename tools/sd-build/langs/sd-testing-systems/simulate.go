//@note Go has a package for tests with a clock that jumps like this one, testing/synctest. It lets real goroutines run in such a world.
//@varies The random numbers are others than those of Python. Here 9 of the 300 worlds are wrong, and the first of them has the seed 53. The diary shows the same mistake, payment 2 comes for the second time after payment 3.
// A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
	"strings"
)

type event struct {
	time     float64
	to, kind string
	payment  int
}

func world(seed uint64, rememberAll bool, log *[]string) int {
	rng := rand.New(rand.NewPCG(seed, 0))
	var events []event
	seen, confirmed := map[int]bool{}, map[int]bool{}
	clock, balance, last := 0.0, 100, 0

	send := func(to, kind string, payment int) {
		copies := 1 // delivered
		switch chance := rng.Float64(); {
		case chance < 0.02:
			copies = 0 // lost
		case chance > 0.98:
			copies = 2 // delivered twice
		}
		for range copies {
			events = append(events, event{clock + 0.01 + rng.Float64()*0.89, to, kind, payment})
		}
	}
	later := func(seconds float64, payment int) {
		events = append(events, event{clock + seconds, "client", "pay", payment})
	}

	for payment := 1; payment <= 3; payment++ { // three payments of 10
		later(float64(payment), payment)
	}
	for len(events) > 0 && clock < 60 {
		next := 0
		for i := range events {
			if events[i].time < events[next].time {
				next = i
			}
		}
		e := events[next]
		events = slices.Delete(events, next, next+1)
		clock = e.time // the clock jumps to the next event
		if log != nil {
			*log = append(*log, fmt.Sprintf("%6.2f s  %-6s %s %d", clock, e.to, e.kind, e.payment))
		}
		switch e.kind {
		case "pay":
			if !confirmed[e.payment] {
				send("bank", "take", e.payment)
				later(2, e.payment) // no answer after two seconds: once more
			}
		case "done":
			confirmed[e.payment] = true
		case "take":
			known := e.payment == last
			if rememberAll {
				known = seen[e.payment]
			}
			if !known {
				balance -= 10
			}
			seen[e.payment] = true
			last = e.payment
			send("client", "done", e.payment)
		}
	}
	return balance
}

const seeds = 300

// wrong gives the seeds of all worlds in which the balance is wrong at the end.
func wrong(rememberAll bool) []uint64 {
	var bad []uint64
	for seed := uint64(0); seed < seeds; seed++ {
		if world(seed, rememberAll, nil) != 70 {
			bad = append(bad, seed)
		}
	}
	return bad
}

func main() {
	bad := wrong(false)
	fmt.Printf("the bank remembers the last payment: %d of %d worlds are wrong, first seed %d\n", len(bad), seeds, bad[0])
	var diary []string
	fmt.Println("seed", bad[0], "again:", world(bad[0], false, &diary), "and again:", world(bad[0], false, nil))
	for _, line := range diary {
		if strings.Contains(line, "take") {
			fmt.Println(line)
		}
	}
	fmt.Println("the bank remembers all payments:", len(wrong(true)), "wrong")
}
