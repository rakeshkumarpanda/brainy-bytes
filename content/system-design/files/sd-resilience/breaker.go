// 6.7 Resilience: when the neighbours are in trouble
// Program "breaker" in Go, from the Brainy Bytes System Design subject.
// Run it with go run breaker.go.

// A circuit breaker. The clock is handed over, so that we can move it by hand.
package main

import (
	"errors"
	"fmt"
)

var errRefused = errors.New("not even tried")

type Breaker struct {
	clock                 func() int
	limit, rest           int
	state                 string
	failures, openedSince int
}

func (b *Breaker) call(work func() (string, error)) (string, error) {
	if b.state == "open" {
		if b.clock() < b.openedSince+b.rest {
			return "", errRefused
		}
		b.state = "half open"
	}
	result, err := work()
	if err != nil {
		b.failures++
		if b.state == "half open" || b.failures >= b.limit {
			b.state, b.openedSince = "open", b.clock()
		}
		return "", err
	}
	b.state, b.failures = "closed", 0
	return result, nil
}

var now = 0

const healthyFrom = 20

func reviews() (string, error) {
	if now < healthyFrom {
		return "", errors.New("no answer after 1 s")
	}
	return "5 stars", nil
}

func main() {
	breaker := &Breaker{clock: func() int { return now }, limit: 3, rest: 10, state: "closed"}
	waited := 0
	for _, second := range []int{0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26} {
		now = second
		answer, err := breaker.call(reviews)
		if err != nil {
			answer = "page without stars (" + err.Error() + ")"
			if !errors.Is(err, errRefused) {
				waited++
			}
		}
		fmt.Printf("second %2d  %-9s %s\n", second, breaker.state, answer)
	}
	fmt.Println("customers who waited for nothing:", waited)
}
