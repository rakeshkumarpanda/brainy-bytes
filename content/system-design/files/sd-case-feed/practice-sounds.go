// 8.2 News feed and notifications
// Assignment: Which events may ring. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-sounds.go.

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
	// your code here
	return []string{}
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
