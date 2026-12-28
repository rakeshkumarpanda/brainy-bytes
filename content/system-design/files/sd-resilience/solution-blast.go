// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-blast.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

// The three lists of the result.
type Blast struct {
	Down []string `json:"down"`
	Part []string `json:"part"`
	Fine []string `json:"fine"`
}

func blast(hands map[string][]int, bad string) Blast {
	dead := map[int]bool{}
	for _, server := range hands[bad] {
		dead[server] = true
	}
	out := Blast{[]string{}, []string{}, []string{}} // empty lists, not nil
	for name, hand := range hands {
		lost := 0
		for _, server := range hand {
			if dead[server] {
				lost++
			}
		}
		switch {
		case name == bad:
			continue
		case lost == 0:
			out.Fine = append(out.Fine, name)
		case lost == len(hand):
			out.Down = append(out.Down, name)
		default:
			out.Part = append(out.Part, name)
		}
	}
	sort.Strings(out.Down)
	sort.Strings(out.Part)
	sort.Strings(out.Fine)
	return out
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
