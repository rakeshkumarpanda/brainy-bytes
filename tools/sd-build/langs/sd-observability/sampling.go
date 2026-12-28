//@varies The random numbers are others than those of Python, so the counts differ a little. The conclusions are the same, the head rule loses nearly all failures and the tail rule keeps every one.
// 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
package main

import (
	"fmt"
	"math/rand/v2"
)

type traceID struct{ high, low uint64 } // 128 bits

type request struct {
	kind string
	id   traceID
}

//@ Everybody who sees this id comes to the same decision.
func head(r request) bool {
	return r.id.low%100 == 0 // 1 of 100, decided from the id alone
}

//@ It may look at the kind, because it waits for the end.
func tail(r request) bool {
	return r.kind != "normal" || r.id.low%100 == 0 // everything strange, and 1 of 100 of the rest
}

// count gives the number of requests of each kind that a rule keeps.
func count(requests []request, rule func(request) bool) map[string]int {
	kept := map[string]int{}
	for _, r := range requests {
		if rule(r) {
			kept[r.kind]++
			kept["all"]++
		}
	}
	return kept
}

func main() {
	rng := rand.New(rand.NewPCG(7, 7))
	requests := make([]request, 200_000)
	for i := range requests {
		kind, luck := "normal", rng.Float64()
		if luck < 0.001 {
			kind = "failed"
		} else if luck < 0.006 {
			kind = "slow"
		}
		//@ The trace id, known from the beginning. The kind of the request is only known at its end.
		requests[i] = request{kind, traceID{rng.Uint64(), rng.Uint64()}} // the kind is known only at the end, the id at the start
	}
	all := count(requests, func(request) bool { return true })

	fmt.Println("rule   kept   of failed   of slow   of normal   share of all")
	show := func(name string, kept map[string]int) {
		of := func(kind string) string { return fmt.Sprintf("%d/%d", kept[kind], all[kind]) }
		n := kept["all"]
		fmt.Printf("%s  %2d,%03d  %9s  %9s  %12s   %.1f%%\n", name, n/1000, n%1000, of("failed"), of("slow"), of("normal"), 100*float64(n)/float64(all["all"]))
	}
	show("head", count(requests, head))
	kept := count(requests, tail)
	show("tail", kept)

	bad := float64(kept["failed"])
	fmt.Printf("counted naively, %.1f%% of the kept traces failed\n", 100*bad/float64(kept["all"]))
	//@ Each normal trace that we kept stands for 100 of its kind.
	share := bad / float64(kept["failed"]+kept["slow"]+100*kept["normal"])
	fmt.Printf("each normal one stands for 100, so the estimate is %.2f%%\n", 100*share)
}
