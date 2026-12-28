// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-siblings.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Clock map[string]int

type Version struct {
	Clock Clock
	Value string
}

// atMost says if no number of a is larger than the one of b. A name that is not in b counts as 0.
func atMost(a, b Clock) bool {
	for name, n := range a {
		if n > b[name] {
			return false
		}
	}
	return true
}

func relation(a, b Clock) string {
	less, more := atMost(a, b), atMost(b, a)
	switch {
	case less && more:
		return "equal"
	case less:
		return "before"
	case more:
		return "after"
	}
	return "concurrent"
}

func keep(versions []Version) []string {
	good := []string{}
	for i, v := range versions {
		drop := false
		for j, other := range versions {
			r := relation(v.Clock, other.Clock)
			if r == "before" || r == "equal" && j < i {
				drop = true
			}
		}
		if !drop {
			good = append(good, v.Value)
		}
	}
	return good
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
	bbCheck("relation(Clock{\"p\": 1}, Clock{\"p\": 2})", "\"before\"", func() any {
		return relation(Clock{"p": 1}, Clock{"p": 2})
	})
	bbCheck("relation(Clock{\"p\": 2}, Clock{\"p\": 1, \"l\": 1})", "\"concurrent\"", func() any {
		return relation(Clock{"p": 2}, Clock{"p": 1, "l": 1})
	})
	bbCheck("relation(Clock{\"p\": 1, \"l\": 0}, Clock{\"p\": 1})", "\"equal\"", func() any {
		return relation(Clock{"p": 1, "l": 0}, Clock{"p": 1})
	})
	bbCheck("keep([]Version{{Clock{\"p\": 1}, \"milk\"}, {Clock{\"p\": 2}, \"tea\"}, {Clock{\"p\": 1, \"l\": 1}, \"rice\"}})", "[\"tea\",\"rice\"]", func() any {
		return keep([]Version{{Clock{"p": 1}, "milk"}, {Clock{"p": 2}, "tea"}, {Clock{"p": 1, "l": 1}, "rice"}})
	})
	bbCheck("keep([]Version{{Clock{\"p\": 2, \"l\": 1}, \"all\"}, {Clock{\"p\": 2}, \"tea\"}, {Clock{\"p\": 1, \"l\": 1}, \"rice\"}})", "[\"all\"]", func() any {
		return keep([]Version{{Clock{"p": 2, "l": 1}, "all"}, {Clock{"p": 2}, "tea"}, {Clock{"p": 1, "l": 1}, "rice"}})
	})
	bbCheck("keep([]Version{{Clock{\"p\": 1}, \"a\"}, {Clock{\"p\": 1}, \"b\"}})", "[\"a\"]", func() any {
		return keep([]Version{{Clock{"p": 1}, "a"}, {Clock{"p": 1}, "b"}})
	})
}
