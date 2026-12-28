// 8.3 Chat and presence
// Assignment: The ticks of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ticks.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type mark [2]int // delivered and read

func ticks(n int, marks ...mark) string {
	delivered, read := true, true
	for _, m := range marks {
		delivered = delivered && m[0] >= n
		read = read && m[1] >= n
	}
	switch {
	case read:
		return "read"
	case delivered:
		return "delivered"
	default:
		return "sent"
	}
}

func merge(old, fresh mark) mark {
	return mark{max(old[0], fresh[0]), max(old[1], fresh[1])}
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
	bbCheck("ticks(5, mark{7, 6}, mark{5, 5})", "\"read\"", func() any {
		return ticks(5, mark{7, 6}, mark{5, 5})
	})
	bbCheck("ticks(5, mark{7, 6}, mark{5, 4})", "\"delivered\"", func() any {
		return ticks(5, mark{7, 6}, mark{5, 4})
	})
	bbCheck("ticks(5, mark{7, 6}, mark{4, 4})", "\"sent\"", func() any {
		return ticks(5, mark{7, 6}, mark{4, 4})
	})
	bbCheck("merge(mark{5, 3}, mark{4, 4})", "[5,4]", func() any {
		return merge(mark{5, 3}, mark{4, 4})
	})
	bbCheck("merge(merge(mark{0, 0}, mark{9, 9}), mark{2, 1})", "[9,9]", func() any {
		return merge(merge(mark{0, 0}, mark{9, 9}), mark{2, 1})
	})
}
