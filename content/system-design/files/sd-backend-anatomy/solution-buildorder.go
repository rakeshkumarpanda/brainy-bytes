// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-buildorder.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

func buildOrder(needs map[string][]string) []string {
	built := map[string]bool{} // every part, and whether it is built already
	for part, list := range needs {
		built[part] = false
		for _, need := range list {
			built[need] = false
		}
	}
	names := []string{}
	for part := range built {
		names = append(names, part)
	}
	sort.Strings(names)
	done := []string{}
	for len(done) < len(names) {
		next := ""
		for _, part := range names {
			if next == "" && !built[part] && allBuilt(needs[part], built) {
				next = part
			}
		}
		if next == "" {
			return nil
		}
		built[next] = true
		done = append(done, next)
	}
	return done
}

func allBuilt(list []string, built map[string]bool) bool {
	for _, part := range list {
		if !built[part] {
			return false
		}
	}
	return true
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
