// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-blast.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// The three lists of the result.
type Blast struct {
	Down []string `json:"down"`
	Part []string `json:"part"`
	Fine []string `json:"fine"`
}

func blast(hands map[string][]int, bad string) Blast {
	// your code here
	return Blast{}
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
	bbCheck("blast(map[string][]int{\"a\": {1, 4}, \"b\": {1, 2}, \"c\": {4, 1}, \"d\": {5, 6}}, \"a\")", "{\"down\":[\"c\"],\"part\":[\"b\"],\"fine\":[\"d\"]}", func() any {
		return blast(map[string][]int{"a": {1, 4}, "b": {1, 2}, "c": {4, 1}, "d": {5, 6}}, "a")
	})
	bbCheck("blast(map[string][]int{\"a\": {1, 2}, \"b\": {1, 2}, \"c\": {3, 4}, \"d\": {3, 4}}, \"c\")", "{\"down\":[\"d\"],\"part\":[],\"fine\":[\"a\",\"b\"]}", func() any {
		return blast(map[string][]int{"a": {1, 2}, "b": {1, 2}, "c": {3, 4}, "d": {3, 4}}, "c")
	})
	bbCheck("blast(map[string][]int{\"a\": {1}}, \"a\")", "{\"down\":[],\"part\":[],\"fine\":[]}", func() any {
		return blast(map[string][]int{"a": {1}}, "a")
	})
}
