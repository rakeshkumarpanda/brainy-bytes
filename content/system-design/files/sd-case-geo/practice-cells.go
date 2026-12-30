// 8.5 Design nearby search and ride hailing
// Assignment: The cells that a circle may touch. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-cells.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type cell [2]int

func cells(x, y, r, size int) []cell {
	// your code here
	return []cell{{x / size, y / size}}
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
	bbCheck("cells(49, 45, 15, 25)", "[[1,1],[1,2],[2,1],[2,2]]", func() any {
		return cells(49, 45, 15, 25)
	})
	bbCheck("cells(12, 12, 5, 25)", "[[0,0]]", func() any {
		return cells(12, 12, 5, 25)
	})
	bbCheck("len(cells(49, 45, 25, 10))", "36", func() any {
		return len(cells(49, 45, 25, 10))
	})
	bbCheck("cells(2, 2, 5, 25)", "[[0,0]]", func() any {
		return cells(2, 2, 5, 25)
	})
}
