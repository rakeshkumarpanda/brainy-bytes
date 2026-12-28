// 8.4 Collaborative editing and offline sync
// Assignment: A deletion that was split. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-rewrite.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type span [2]int // start and length. The word range belongs to the language

func rewrite(start, length, q, n int) []span {
	if q <= start {
		return []span{{start + n, length}}
	}
	if q >= start+length {
		return []span{{start, length}}
	}
	left := q - start
	return []span{{start, left}, {start + n, length - left}}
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
	bbCheck("rewrite(5, 3, 2, 4)", "[[9,3]]", func() any {
		return rewrite(5, 3, 2, 4)
	})
	bbCheck("rewrite(5, 3, 8, 4)", "[[5,3]]", func() any {
		return rewrite(5, 3, 8, 4)
	})
	bbCheck("rewrite(5, 3, 5, 1)", "[[6,3]]", func() any {
		return rewrite(5, 3, 5, 1)
	})
	bbCheck("rewrite(5, 3, 6, 2)", "[[5,1],[7,2]]", func() any {
		return rewrite(5, 3, 6, 2)
	})
	bbCheck("rewrite(0, 10, 9, 1)", "[[0,9],[1,1]]", func() any {
		return rewrite(0, 10, 9, 1)
	})
}
