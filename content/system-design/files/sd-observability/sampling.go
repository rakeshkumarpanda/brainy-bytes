// 7.1 Observability: seeing inside a running system
// Program "sampling" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run sampling.go.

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

func head(r request) bool {
	return r.id.low%100 == 0 // 1 of 100, decided from the id alone
}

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
	share := bad / float64(kept["failed"]+kept["slow"]+100*kept["normal"])
	fmt.Printf("each normal one stands for 100, so the estimate is %.2f%%\n", 100*share)
}
