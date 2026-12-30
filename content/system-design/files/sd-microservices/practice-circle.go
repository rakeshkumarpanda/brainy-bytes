// 6.8 Monolith to microservices and back
// Assignment: Find the circle between modules. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-circle.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func circle(uses map[string][]string) []string {
	// A module that is not in uses gives an empty list. A map has no order, so sort the result.
	return []string{"your code here"}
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
