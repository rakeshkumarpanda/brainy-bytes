// 7.8 Security and privacy architecture
// Assignment: What can a stolen part reach. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-reach.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

func reach(rights map[string][]string, start string) []string {
	seen := map[string]bool{start: true}
	todo := []string{start}
	found := []string{}
	for len(todo) > 0 {
		part := todo[0]
		todo = todo[1:]
		for _, next := range rights[part] {
			if !seen[next] {
				seen[next] = true
				todo = append(todo, next)
				found = append(found, next)
			}
		}
	}
	slices.Sort(found)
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
	bbCheck("reach(map[string][]string{\"web\": {\"orders\"}, \"orders\": {\"db\", \"queue\"}, \"queue\": {}, \"db\": {}, \"salaries\": {\"db\"}}, \"web\")", "[\"db\",\"orders\",\"queue\"]", func() any {
		return reach(map[string][]string{"web": {"orders"}, "orders": {"db", "queue"}, "queue": {}, "db": {}, "salaries": {"db"}}, "web")
	})
	bbCheck("reach(map[string][]string{\"web\": {}, \"orders\": {\"db\"}, \"db\": {}}, \"web\")", "[]", func() any {
		return reach(map[string][]string{"web": {}, "orders": {"db"}, "db": {}}, "web")
	})
	bbCheck("reach(map[string][]string{\"a\": {\"b\"}, \"b\": {\"c\"}, \"c\": {\"a\"}}, \"a\")", "[\"b\",\"c\"]", func() any {
		return reach(map[string][]string{"a": {"b"}, "b": {"c"}, "c": {"a"}}, "a")
	})
	bbCheck("reach(map[string][]string{\"build\": {\"registry\", \"secrets\"}, \"secrets\": {\"db\", \"payments\"}}, \"build\")", "[\"db\",\"payments\",\"registry\",\"secrets\"]", func() any {
		return reach(map[string][]string{"build": {"registry", "secrets"}, "secrets": {"db", "payments"}}, "build")
	})
}
