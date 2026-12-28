// 2.4 Object and blob storage
// Assignment: Find orphans and broken rows. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-cleaner.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Row struct {
	State string
	Time  int
}

func audit(rows map[string]Row, objects map[string]int, now int) [][]string {
	// your code here. Return [][]string{remove, report} and start both with []string{}, because nil is not an empty list in JSON
	return [][]string{{"?"}, {"?"}}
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
	bbCheck("audit(map[string]Row{\"a\": {\"ready\", 0}, \"b\": {\"ready\", 0}}, map[string]int{\"a\": 1}, 50)", "[[],[\"b\"]]", func() any {
		return audit(map[string]Row{"a": {"ready", 0}, "b": {"ready", 0}}, map[string]int{"a": 1}, 50)
	})
	bbCheck("audit(map[string]Row{}, map[string]int{\"x\": 10, \"y\": 40}, 50)", "[[\"x\"],[]]", func() any {
		return audit(map[string]Row{}, map[string]int{"x": 10, "y": 40}, 50)
	})
	bbCheck("audit(map[string]Row{\"d\": {\"deleted\", 45}}, map[string]int{\"d\": 1}, 50)", "[[\"d\"],[]]", func() any {
		return audit(map[string]Row{"d": {"deleted", 45}}, map[string]int{"d": 1}, 50)
	})
	bbCheck("audit(map[string]Row{\"w\": {\"waiting\", 49}}, map[string]int{}, 50)", "[[],[]]", func() any {
		return audit(map[string]Row{"w": {"waiting", 49}}, map[string]int{}, 50)
	})
}
