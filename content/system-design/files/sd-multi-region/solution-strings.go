// 7.5 Several regions and disaster recovery
// Assignment: Pull at the hidden strings. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-strings.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func brokenSteps(steps []string, needs map[string][]string, dead map[string]bool) []string {
	broken := []string{} // not nil, so that an empty result is printed as []
	for _, step := range steps {
		if hit(step, needs, dead) {
			broken = append(broken, step)
		}
	}
	return broken
}

func hit(name string, needs map[string][]string, dead map[string]bool) bool {
	seen, todo := map[string]bool{}, []string{name}
	for len(todo) > 0 {
		x := todo[0]
		todo = todo[1:]
		if dead[x] {
			return true
		}
		if !seen[x] {
			seen[x] = true
			todo = append(todo, needs[x]...)
		}
	}
	return false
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
	bbCheck("brokenSteps([]string{\"login\", \"promote\", \"dns\"}, map[string][]string{\"login\": {\"idp\"}, \"idp\": {\"db-a\"}, \"dns\": {\"control\"}}, map[string]bool{\"db-a\": true})", "[\"login\"]", func() any {
		return brokenSteps([]string{"login", "promote", "dns"}, map[string][]string{"login": {"idp"}, "idp": {"db-a"}, "dns": {"control"}}, map[string]bool{"db-a": true})
	})
	bbCheck("brokenSteps([]string{\"login\", \"promote\", \"dns\"}, map[string][]string{\"login\": {\"idp\"}, \"idp\": {\"db-a\"}, \"dns\": {\"control\"}}, map[string]bool{\"db-a\": true, \"control\": true})", "[\"login\",\"dns\"]", func() any {
		return brokenSteps([]string{"login", "promote", "dns"}, map[string][]string{"login": {"idp"}, "idp": {"db-a"}, "dns": {"control"}}, map[string]bool{"db-a": true, "control": true})
	})
	bbCheck("brokenSteps([]string{\"a\"}, map[string][]string{\"a\": {\"b\"}, \"b\": {\"a\"}}, map[string]bool{\"c\": true})", "[]", func() any {
		return brokenSteps([]string{"a"}, map[string][]string{"a": {"b"}, "b": {"a"}}, map[string]bool{"c": true})
	})
	bbCheck("brokenSteps([]string{\"a\", \"b\"}, nil, map[string]bool{\"b\": true})", "[\"b\"]", func() any {
		return brokenSteps([]string{"a", "b"}, nil, map[string]bool{"b": true})
	})
}
