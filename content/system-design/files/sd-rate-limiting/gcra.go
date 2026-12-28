// 2.6 Rate limiting and load shedding
// Program "gcra" in Go, from the Brainy Bytes System Design subject.
// Run it with go run gcra.go.

// GCRA: the same decisions as a token bucket, with one number instead of two.
package main

import (
	"fmt"
	"math/rand/v2"
)

const step, size = 2000, 4 // one request every 2,000 ms, and up to 4 at once

type bucket struct{ tokens, last int } // counted in ms, so that nothing is rounded

func (b *bucket) allow(now int) bool {
	b.tokens = min(size*step, b.tokens+now-b.last)
	b.last = now
	if b.tokens < step {
		return false
	}
	b.tokens -= step
	return true
}

type gcra struct{ due int } // when the next request would come at an even pace

func (g *gcra) allow(now int) bool {
	start := max(g.due, now)
	if start-now > (size-1)*step { // how far ahead of the pace may somebody be
		return false
	}
	g.due = start + step
	return true
}

func main() {
	random := rand.New(rand.NewPCG(24, 24))
	two := &bucket{tokens: size * step}
	one := &gcra{}
	now, yes, same := 0, 0, 0
	for range 100 {
		now += random.IntN(2600)
		a, b := two.allow(now), one.allow(now)
		if a {
			yes++
		}
		if a == b {
			same++
		}
	}
	fmt.Println("allowed", yes, "of 100, equal decisions:", same)
}
