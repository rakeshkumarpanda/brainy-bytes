// 6.5 Multi-tenancy: many customers on one system
// Assignment: Which keys mix customers?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-mixed.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

type entry struct{ tenant, action, key string }

func mixed(log []entry) []string {
	last, bad := map[string]string{}, map[string]bool{}
	for _, e := range log {
		owner, known := last[e.key]
		if e.action == "set" {
			last[e.key] = e.tenant
		} else if known && owner != e.tenant {
			bad[e.key] = true
		}
	}
	keys := []string{}
	for key := range bad {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	return keys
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
	bbCheck("mixed([]entry{{\"north\", \"set\", \"total\"}, {\"south\", \"get\", \"total\"}})", "[\"total\"]", func() any {
		return mixed([]entry{{"north", "set", "total"}, {"south", "get", "total"}})
	})
	bbCheck("mixed([]entry{{\"north\", \"set\", \"n:total\"}, {\"south\", \"set\", \"s:total\"}, {\"north\", \"get\", \"n:total\"}, {\"south\", \"get\", \"s:total\"}})", "[]", func() any {
		return mixed([]entry{{"north", "set", "n:total"}, {"south", "set", "s:total"}, {"north", "get", "n:total"}, {"south", "get", "s:total"}})
	})
	bbCheck("mixed([]entry{{\"north\", \"set\", \"a\"}, {\"south\", \"set\", \"a\"}, {\"south\", \"get\", \"a\"}})", "[]", func() any {
		return mixed([]entry{{"north", "set", "a"}, {"south", "set", "a"}, {"south", "get", "a"}})
	})
	bbCheck("mixed([]entry{{\"north\", \"set\", \"b\"}, {\"south\", \"set\", \"b\"}, {\"north\", \"get\", \"b\"}, {\"south\", \"get\", \"c\"}, {\"x\", \"set\", \"a\"}, {\"y\", \"get\", \"a\"}, {\"y\", \"get\", \"a\"}})", "[\"a\",\"b\"]", func() any {
		return mixed([]entry{{"north", "set", "b"}, {"south", "set", "b"}, {"north", "get", "b"}, {"south", "get", "c"}, {"x", "set", "a"}, {"y", "get", "a"}, {"y", "get", "a"}})
	})
	bbCheck("mixed([]entry{})", "[]", func() any {
		return mixed([]entry{})
	})
}
