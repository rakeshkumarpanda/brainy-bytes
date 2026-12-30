// 2.6 Rate limiting and load shedding
// Program "bucket" in Go, from the Brainy Bytes System Design subject.
// Run it with go run bucket.go.

// A token bucket without a clock that ticks. The tokens are worked out when a request comes.
package main

import "fmt"

type Bucket struct {
	size, rate   float64
	tokens, last float64
}

func NewBucket(size, perSecond float64) *Bucket {
	return &Bucket{size: size, rate: perSecond, tokens: size} // a new customer starts with a full bucket
}

func (b *Bucket) Allow(now float64) bool {
	gained := (now - b.last) * b.rate
	b.tokens = min(b.size, b.tokens+gained) // never more than the bucket can hold
	b.last = now
	if b.tokens < 1 {
		return false
	}
	b.tokens--
	return true
}

func main() {
	bucket := NewBucket(4, 0.5)
	for _, now := range []float64{0, 0, 0, 0, 0, 1, 2, 2.5, 4, 20, 20} {
		answer := "no "
		if bucket.Allow(now) {
			answer = "yes"
		}
		fmt.Printf("second %4v: %s   %.2f tokens left\n", now, answer, bucket.tokens)
	}
}
