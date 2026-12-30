// 8.13 Object oriented design and patterns
// Program "open" in Go, from the Brainy Bytes System Design subject.
// Run it with go run open.go.

// Prices by kind of guest. A new kind is a new type and one more entry, and total is never opened again.
package main

import "fmt"

type PriceRule interface {
	Price(cents int) int
}

type FullPrice struct{}

func (*FullPrice) Price(cents int) int { return cents }

type StudentPrice struct{}

func (*StudentPrice) Price(cents int) int { return cents * 70 / 100 }

type StaffPrice struct{}

func (*StaffPrice) Price(cents int) int { return max(0, cents-200) }

var rules = map[string]PriceRule{"guest": &FullPrice{}, "student": &StudentPrice{}, "staff": &StaffPrice{}}

func total(kind string, dishes []int) int {
	rule, sum := rules[kind], 0
	for _, cents := range dishes {
		sum += rule.Price(cents)
	}
	return sum
}

// HappyHour was added on Friday, in a new file.
type HappyHour struct{}

func (*HappyHour) Price(cents int) int { return cents / 2 }

func main() {
	lunch := []int{650, 250}
	for _, kind := range []string{"guest", "student", "staff"} {
		fmt.Printf("%-8s%5d\n", kind, total(kind, lunch))
	}

	rules["happy"] = &HappyHour{}
	fmt.Printf("%-8s%5d\n", "happy", total("happy", lunch))
}
