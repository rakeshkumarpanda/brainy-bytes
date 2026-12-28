// 6.8 Monolith to microservices and back
// Assignment: Find the circle between modules. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-circle.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

func circle(uses map[string][]string) []string {
	reach := func(start string) map[string]bool {
		seen := map[string]bool{}
		todo := append([]string{}, uses[start]...)
		for len(todo) > 0 {
			m := todo[len(todo)-1]
			todo = todo[:len(todo)-1]
			if !seen[m] {
				seen[m] = true
				todo = append(todo, uses[m]...)
			}
		}
		return seen
	}
	found := []string{}
	for m := range uses {
		if reach(m)[m] {
			found = append(found, m)
		}
	}
	sort.Strings(found)
	return found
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
	bbCheck("circle(map[string][]string{\"orders\": {\"catalogue\"}, \"payment\": {\"orders\"}, \"catalogue\": {}})", "[]", func() any {
		return circle(map[string][]string{"orders": {"catalogue"}, "payment": {"orders"}, "catalogue": {}})
	})
	bbCheck("circle(map[string][]string{\"orders\": {\"payment\"}, \"payment\": {\"orders\"}, \"reports\": {\"orders\"}})", "[\"orders\",\"payment\"]", func() any {
		return circle(map[string][]string{"orders": {"payment"}, "payment": {"orders"}, "reports": {"orders"}})
	})
	bbCheck("circle(map[string][]string{\"a\": {\"b\"}, \"b\": {\"c\"}, \"c\": {\"a\"}, \"d\": {\"d\"}})", "[\"a\",\"b\",\"c\",\"d\"]", func() any {
		return circle(map[string][]string{"a": {"b"}, "b": {"c"}, "c": {"a"}, "d": {"d"}})
	})
	bbCheck("circle(map[string][]string{\"a\": {\"x\"}})", "[]", func() any {
		return circle(map[string][]string{"a": {"x"}})
	})
}
