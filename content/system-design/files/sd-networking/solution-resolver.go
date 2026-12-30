// 1.2 Networking that changes designs
// Assignment: A caching resolver. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-resolver.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type lookup struct {
	second int
	name   string
}

func upstreamQueries(lookups []lookup, ttl int) int {
	expires := map[string]int{}
	count := 0
	for _, look := range lookups {
		if until, ok := expires[look.name]; ok && look.second < until {
			continue
		}
		expires[look.name] = look.second + ttl
		count++
	}
	return count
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
	bbCheck("upstreamQueries([]lookup{{0, \"a\"}, {1, \"a\"}, {3, \"b\"}, {4, \"a\"}, {6, \"a\"}, {7, \"b\"}, {12, \"a\"}}, 5)", "4", func() any {
		return upstreamQueries([]lookup{{0, "a"}, {1, "a"}, {3, "b"}, {4, "a"}, {6, "a"}, {7, "b"}, {12, "a"}}, 5)
	})
	bbCheck("upstreamQueries([]lookup{{0, \"a\"}, {59, \"a\"}, {60, \"a\"}}, 60)", "2", func() any {
		return upstreamQueries([]lookup{{0, "a"}, {59, "a"}, {60, "a"}}, 60)
	})
	bbCheck("upstreamQueries([]lookup{}, 30)", "0", func() any {
		return upstreamQueries([]lookup{}, 30)
	})
	bbCheck("upstreamQueries([]lookup{{0, \"x\"}, {0, \"y\"}, {0, \"x\"}}, 1)", "2", func() any {
		return upstreamQueries([]lookup{{0, "x"}, {0, "y"}, {0, "x"}}, 1)
	})
}
