//@note The answers are maps, as if they came from JSON, because a map can lose a field. The shop reads each field through the function field, and so the stand-in learns what was used.
//@varies The words for the kinds are those of Go, string and int. The verdicts are the same.
// The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
package main

import (
	"fmt"
	"log"
	"maps"
	"slices"
)

type Answer map[string]any

type Prices interface {
	Get(path string) (field func(name string) any, err error)
}

type version struct {
	name   string
	answer Answer
}

type Promise struct {
	Path  string
	Needs map[string]string
}

var contract []Promise

// StandIn answers like the price service and remembers what was asked and what was used.
type StandIn struct {
	path   string
	answer Answer
	used   map[string]bool
}

func (s *StandIn) Get(path string) (func(string) any, error) {
	if path != s.path {
		return nil, fmt.Errorf("nobody expected the question %s", path)
	}
	return func(name string) any {
		s.used[name] = true
		return s.answer[name]
	}, nil
}

func (s *StandIn) WriteDown() {
	needs := map[string]string{}
	for name := range s.used {
		needs[name] = fmt.Sprintf("%T", s.answer[name])
	}
	contract = append(contract, Promise{s.path, needs})
}

func label(prices Prices, item int) (string, error) { // the code of the shop
	field, err := prices.Get(fmt.Sprintf("/price/%d", item))
	if err != nil {
		return "", err
	}
	title, ok1 := field("title").(string)
	cents, ok2 := field("cents").(int)
	if !ok1 || !ok2 {
		return "", fmt.Errorf("the shop cannot read this price")
	}
	return fmt.Sprintf("%s: %.2f", title, float64(cents)/100), nil
}

func verify(service func(path string) Answer) any { // runs in the build of the price service
	var problems []string
	for _, c := range contract {
		answer := service(c.Path)
		for _, name := range slices.Sorted(maps.Keys(c.Needs)) {
			got := "missing"
			if value, there := answer[name]; there {
				got = fmt.Sprintf("%T", value)
			}
			if got != c.Needs[name] {
				problems = append(problems, fmt.Sprintf("%s should be %s, is %s", name, c.Needs[name], got))
			}
		}
	}
	if len(problems) == 0 {
		return "all fine"
	}
	return problems
}

func main() {
	prices := &StandIn{"/price/7", Answer{"title": "Atlas", "cents": 1250, "currency": "EUR"}, map[string]bool{}}
	text, err := label(prices, 7)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("test of the shop:", text)
	prices.WriteDown()
	fmt.Printf("contract: %+v\n", contract)

	versions := []version{
		{"today", Answer{"title": "Atlas", "cents": 1250, "currency": "EUR"}},
		{"new field weight, currency dropped", Answer{"title": "Atlas", "cents": 1250, "weight": 800}},
		{"cents became text", Answer{"title": "Atlas", "cents": "1250", "currency": "EUR"}},
		{"cents renamed to amount", Answer{"title": "Atlas", "amount": 1250, "currency": "EUR"}},
	}
	for _, v := range versions {
		answer := v.answer
		fmt.Printf("%-36s %v\n", v.name, verify(func(string) Answer { return answer }))
	}
}
