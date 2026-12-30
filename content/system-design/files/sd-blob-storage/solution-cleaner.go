// 2.4 Object and blob storage
// Assignment: Find orphans and broken rows. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-cleaner.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type Row struct {
	State string
	Time  int
}

func audit(rows map[string]Row, objects map[string]int, now int) [][]string {
	remove, report := []string{}, []string{}
	for key, written := range objects {
		row, ok := rows[key]
		if ok && row.State == "deleted" || !ok && now-written > 24 {
			remove = append(remove, key)
		}
	}
	for key, row := range rows {
		if _, ok := objects[key]; row.State == "ready" && !ok {
			report = append(report, key)
		}
	}
	slices.Sort(remove) // a map has no order
	slices.Sort(report)
	return [][]string{remove, report}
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
