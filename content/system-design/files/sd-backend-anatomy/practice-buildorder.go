// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-buildorder.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func buildOrder(needs map[string][]string) []string {
	// your code here. Return nil if there is a circle, and an empty slice if there are no parts
	return []string{"?"}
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
	bbCheck("buildOrder(map[string][]string{\"service\": {\"repo\", \"clock\"}, \"repo\": {\"pool\"}, \"pool\": {\"config\"}})", "[\"clock\",\"config\",\"pool\",\"repo\",\"service\"]", func() any {
		return buildOrder(map[string][]string{"service": {"repo", "clock"}, "repo": {"pool"}, "pool": {"config"}})
	})
	bbCheck("buildOrder(map[string][]string{\"orders\": {\"invoices\"}, \"invoices\": {\"orders\"}})", "null", func() any {
		return buildOrder(map[string][]string{"orders": {"invoices"}, "invoices": {"orders"}})
	})
	bbCheck("buildOrder(map[string][]string{\"web\": {\"orders\"}, \"admin\": {\"orders\"}, \"orders\": {}})", "[\"orders\",\"admin\",\"web\"]", func() any {
		return buildOrder(map[string][]string{"web": {"orders"}, "admin": {"orders"}, "orders": {}})
	})
	bbCheck("buildOrder(map[string][]string{})", "[]", func() any {
		return buildOrder(map[string][]string{})
	})
}
