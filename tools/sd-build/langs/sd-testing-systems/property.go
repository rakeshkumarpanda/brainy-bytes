//@note Go has a finished tool for this, the package pgregory.net/rapid. The fuzzing of go test also invents inputs and makes a failing one smaller.
//@varies The random bills are others than those of Python. Here the first bill that fails has 74,444 cents for 17 people, and after 19 steps the simplest case is the same. The seed with which the tester gets stuck is 5 here, and it stops at 1,101 cents for two people.
// A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
)

type bill struct{ cents, people int }

func split(b bill) []int { // the code under test: share a bill
	parts := make([]int, b.people)
	for i := range parts {
		parts[i] = b.cents / b.people
	}
	return parts
}

func splitFair(b bill) []int {
	parts := split(b)
	for i := range b.cents % b.people {
		parts[i]++
	}
	return parts
}

func nothingLost(f func(bill) []int, b bill) bool { // the property, true for every bill
	parts, sum := f(b), 0
	for _, part := range parts {
		sum += part
	}
	return sum == b.cents && slices.Max(parts)-slices.Min(parts) <= 1
}

func simpler(b bill) []bill {
	var ideas []bill
	for _, c := range []int{0, b.cents / 2, b.cents - 1} {
		if 0 <= c && c < b.cents {
			ideas = append(ideas, bill{c, b.people})
		}
	}
	for _, p := range []int{b.people / 2, b.people - 1} {
		if 1 <= p && p < b.people {
			ideas = append(ideas, bill{b.cents, p})
		}
	}
	return ideas
}

func hunt(f func(bill) []int, runs int, seed uint64) string {
	rng := rand.New(rand.NewPCG(seed, seed))
	fails := func(b bill) bool { return !nothingLost(f, b) }
	for i := 1; i <= runs; i++ {
		b := bill{rng.IntN(100_001), 1 + rng.IntN(20)}
		if !fails(b) {
			continue
		}
		fmt.Printf("  try %d: fails for (%d, %d)\n", i, b.cents, b.people)
		steps := 0
		for {
			ideas := simpler(b)
			next := slices.IndexFunc(ideas, fails)
			if next < 0 {
				return fmt.Sprintf("simplest case after %d steps: (%d, %d) gives %d", steps, b.cents, b.people, f(b))
			}
			b = ideas[next]
			steps++
		}
	}
	return fmt.Sprintf("%d bills, no failure", runs)
}

func main() {
	fmt.Println("two examples by hand:", split(bill{100, 4}), split(bill{90, 3}))
	fmt.Println("split:")
	fmt.Println(" ", hunt(split, 100, 4))
	fmt.Println("split_fair:")
	fmt.Println(" ", hunt(splitFair, 100, 4))
}
