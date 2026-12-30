// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-pncounter.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "maps"

type Counts map[string]int

type State struct{ Plus, Minus Counts }

func change(state State, me string, n int) State {
	plus, minus := maps.Clone(state.Plus), maps.Clone(state.Minus)
	if n > 0 {
		plus[me] += n
	} else if n < 0 {
		minus[me] -= n
	}
	return State{plus, minus}
}

func larger(x, y Counts) Counts {
	all := maps.Clone(x)
	for device, n := range y {
		all[device] = max(all[device], n)
	}
	return all
}

func merge(a, b State) State {
	return State{larger(a.Plus, b.Plus), larger(a.Minus, b.Minus)}
}

func value(state State) int {
	total := 0
	for _, n := range state.Plus {
		total += n
	}
	for _, n := range state.Minus {
		total -= n
	}
	return total
}

// parts puts the two maps into one list, so that the tests can print them.
func parts(s State) []Counts { return []Counts{s.Plus, s.Minus} }

// oldAfterChange calls change and then returns the old state. The last test uses it.
func oldAfterChange(s State, me string, n int) State {
	change(s, me, n)
	return s
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("value(change(State{Counts{}, Counts{}}, \"a\", 5))", "5", func() any {
		return value(change(State{Counts{}, Counts{}}, "a", 5))
	})
	bbCheck("value(change(change(State{Counts{}, Counts{}}, \"a\", 5), \"a\", -7))", "-2", func() any {
		return value(change(change(State{Counts{}, Counts{}}, "a", 5), "a", -7))
	})
	bbCheck("parts(merge(State{Counts{\"a\": 5}, Counts{}}, State{Counts{\"a\": 3, \"b\": 2}, Counts{\"a\": 1}}))", "[{\"a\":5,\"b\":2},{\"a\":1}]", func() any {
		return parts(merge(State{Counts{"a": 5}, Counts{}}, State{Counts{"a": 3, "b": 2}, Counts{"a": 1}}))
	})
	bbCheck("value(merge(merge(State{Counts{\"a\": 5}, Counts{}}, State{Counts{\"b\": 2}, Counts{\"b\": 1}}), State{Counts{\"b\": 2}, Counts{\"b\": 1}}))", "6", func() any {
		return value(merge(merge(State{Counts{"a": 5}, Counts{}}, State{Counts{"b": 2}, Counts{"b": 1}}), State{Counts{"b": 2}, Counts{"b": 1}}))
	})
	bbCheck("parts(oldAfterChange(State{Counts{\"a\": 1}, Counts{}}, \"a\", 1))", "[{\"a\":1},{}]", func() any {
		return parts(oldAfterChange(State{Counts{"a": 1}, Counts{}}, "a", 1))
	})
}
