// 8.2 News feed and notifications
// Assignment: Which events may ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-sounds.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type event struct {
	second int
	id     string
	kind   string
}

// off is a set: off["ad"] is true if the kind "ad" is switched off.
func sounds(events []event, off map[string]bool, limit int) []string {
	seen := map[string]bool{}
	counted := []int{} // the seconds of the sounds that count, the oldest one first
	out := []string{}
	for _, e := range events {
		if seen[e.id] || off[e.kind] {
			continue
		}
		seen[e.id] = true
		if e.kind == "order" {
			out = append(out, e.id)
			continue
		}
		for len(counted) > 0 && counted[0] <= e.second-3600 {
			counted = counted[1:]
		}
		if len(counted) < limit {
			counted = append(counted, e.second)
			out = append(out, e.id)
		}
	}
	return out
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
	bbCheck("sounds([]event{{0, \"a\", \"comment\"}, {5, \"a\", \"comment\"}, {9, \"b\", \"ad\"}}, map[string]bool{\"ad\": true}, 2)", "[\"a\"]", func() any {
		return sounds([]event{{0, "a", "comment"}, {5, "a", "comment"}, {9, "b", "ad"}}, map[string]bool{"ad": true}, 2)
	})
	bbCheck("sounds([]event{{0, \"a\", \"reply\"}, {10, \"b\", \"reply\"}, {20, \"c\", \"order\"}, {30, \"d\", \"reply\"}}, nil, 2)", "[\"a\",\"b\",\"c\"]", func() any {
		return sounds([]event{{0, "a", "reply"}, {10, "b", "reply"}, {20, "c", "order"}, {30, "d", "reply"}}, nil, 2)
	})
	bbCheck("sounds([]event{{0, \"a\", \"reply\"}, {3600, \"b\", \"reply\"}}, nil, 1)", "[\"a\",\"b\"]", func() any {
		return sounds([]event{{0, "a", "reply"}, {3600, "b", "reply"}}, nil, 1)
	})
	bbCheck("sounds([]event{{0, \"a\", \"reply\"}, {3599, \"b\", \"reply\"}, {3601, \"c\", \"reply\"}}, nil, 1)", "[\"a\",\"c\"]", func() any {
		return sounds([]event{{0, "a", "reply"}, {3599, "b", "reply"}, {3601, "c", "reply"}}, nil, 1)
	})
}
