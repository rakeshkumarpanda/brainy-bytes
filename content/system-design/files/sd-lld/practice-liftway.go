// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-liftway.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func visits(floor int, calls []int) []any {
	// your code here. Return []any{order, way}
	return []any{[]int{}, -1}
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
	bbCheck("visits(3, []int{5, 2, 8, 1})", "[[2,1,5,8],9]", func() any {
		return visits(3, []int{5, 2, 8, 1})
	})
	bbCheck("visits(4, []int{7, 1, 5})", "[[5,7,1],9]", func() any {
		return visits(4, []int{7, 1, 5})
	})
	bbCheck("visits(5, []int{6, 4, 5, 6})", "[[5,4,6],3]", func() any {
		return visits(5, []int{6, 4, 5, 6})
	})
	bbCheck("visits(2, nil)", "[[],0]", func() any {
		return visits(2, nil)
	})
}
