// 8.3 Chat and presence
// Assignment: A phone that notices holes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-receive.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// all puts the three results of receive into one list, so that the tests can print them.
func all(shown []int, have int, missing []int) []any { return []any{shown, have, missing} }

func receive(have int, incoming []int) (shown []int, newHave int, missing []int) {
	// your code here
	return []int{}, -1, []int{}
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
	bbCheck("all(receive(50, []int{51, 52, 53}))", "[[51,52,53],53,[]]", func() any {
		return all(receive(50, []int{51, 52, 53}))
	})
	bbCheck("all(receive(50, []int{52, 51, 52, 54}))", "[[51,52],52,[53]]", func() any {
		return all(receive(50, []int{52, 51, 52, 54}))
	})
	bbCheck("all(receive(50, []int{49, 50}))", "[[],50,[]]", func() any {
		return all(receive(50, []int{49, 50}))
	})
	bbCheck("all(receive(0, []int{3, 2, 5}))", "[[],0,[1,4]]", func() any {
		return all(receive(0, []int{3, 2, 5}))
	})
	bbCheck("all(receive(0, []int{3, 2, 1}))", "[[1,2,3],3,[]]", func() any {
		return all(receive(0, []int{3, 2, 1}))
	})
}
