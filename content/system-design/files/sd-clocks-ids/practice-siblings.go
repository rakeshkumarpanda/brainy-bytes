// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-siblings.go.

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

func relation(a, b Clock) string {
	// your code here
	return "equal"
}

func keep(versions []Version) []string {
	// your code here
	values := []string{}
	for _, v := range versions {
		values = append(values, v.Value)
	}
	return values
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
