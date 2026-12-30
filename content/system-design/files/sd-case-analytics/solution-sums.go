// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Sums with late and repeated clicks. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-sums.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type click struct {
	id                string
	happened, arrived int
}

// both puts the two results of sums into one list, so that the tests can print them.
func both(live, late map[int]int) []any { return []any{live, late} }

func sums(clicks []click, wait int) (live, late map[int]int) {
	live, late = map[int]int{}, map[int]int{}
	seen := map[string]bool{}
	for _, c := range clicks {
		if seen[c.id] {
			continue
		}
		seen[c.id] = true
		minute := c.happened / 60
		if c.arrived <= (minute+1)*60+wait {
			live[minute]++
		} else {
			late[minute]++
		}
	}
	return live, late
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
	bbCheck("both(sums([]click{{\"a\", 5, 7}, {\"b\", 50, 66}, {\"b\", 50, 68}, {\"c\", 62, 63}, {\"d\", 58, 95}}, 10))", "[{\"0\":2,\"1\":1},{\"0\":1}]", func() any {
		return both(sums([]click{{"a", 5, 7}, {"b", 50, 66}, {"b", 50, 68}, {"c", 62, 63}, {"d", 58, 95}}, 10))
	})
	bbCheck("both(sums([]click{{\"a\", 59, 70}, {\"b\", 59, 71}}, 10))", "[{\"0\":1},{\"0\":1}]", func() any {
		return both(sums([]click{{"a", 59, 70}, {"b", 59, 71}}, 10))
	})
	bbCheck("both(sums([]click{{\"a\", 1, 200}, {\"a\", 1, 201}}, 0))", "[{},{\"0\":1}]", func() any {
		return both(sums([]click{{"a", 1, 200}, {"a", 1, 201}}, 0))
	})
	bbCheck("both(sums([]click{}, 10))", "[{},{}]", func() any {
		return both(sums([]click{}, 10))
	})
}
