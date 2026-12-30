// 8.6 Design ticket booking and flash sales
// Assignment: Who still has a chance. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-line.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "math"

// both puts the two results of line into one list, so that the tests can print them.
func both(chance bool, minutes int) []any { return []any{chance, minutes} }

func line(tickets, basket, share float64, number, perMinute int) (chance bool, minutes int) {
	last := tickets / basket / share
	if float64(number) > last {
		return false, 0
	}
	return true, int(math.Ceil(float64(number) / float64(perMinute)))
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
	bbCheck("both(line(60000, 2.5, 0.6, 5120, 3000))", "[true,2]", func() any {
		return both(line(60000, 2.5, 0.6, 5120, 3000))
	})
	bbCheck("both(line(60000, 2.5, 0.6, 40001, 3000))", "[false,0]", func() any {
		return both(line(60000, 2.5, 0.6, 40001, 3000))
	})
	bbCheck("both(line(100, 1, 0.5, 200, 50))", "[true,4]", func() any {
		return both(line(100, 1, 0.5, 200, 50))
	})
	bbCheck("both(line(100, 1, 0.5, 201, 50))", "[false,0]", func() any {
		return both(line(100, 1, 0.5, 201, 50))
	})
}
