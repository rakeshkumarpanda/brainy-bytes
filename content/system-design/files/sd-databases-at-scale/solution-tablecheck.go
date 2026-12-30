// 3.7 Databases at scale
// Assignment: Which tables are in danger. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-tablecheck.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Table struct {
	Name            string
	Rows, Dead, Age int
	Scale           float64 // 0 means that nothing was set, then take 0.2
}

func inDanger(tables []Table, oldestTxMinutes int) []string {
	out := []string{}
	dirty := false
	for _, t := range tables {
		scale := t.Scale
		if scale == 0 {
			scale = 0.2
		}
		due := float64(t.Dead) > 50+scale*float64(t.Rows)
		bloated := t.Dead > t.Rows
		dirty = dirty || due || bloated
		if due {
			out = append(out, t.Name+": vacuum due")
		}
		if bloated {
			out = append(out, t.Name+": bloated")
		}
		if t.Age > 500_000_000 {
			out = append(out, t.Name+": freeze now")
		}
	}
	if dirty && oldestTxMinutes > 30 {
		out = append(out, "close the old transaction first")
	}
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
	bbCheck("inDanger([]Table{{Name: \"a\", Rows: 1000, Dead: 250, Age: 5}}, 0)", "[]", func() any {
		return inDanger([]Table{{Name: "a", Rows: 1000, Dead: 250, Age: 5}}, 0)
	})
	bbCheck("inDanger([]Table{{Name: \"a\", Rows: 1000, Dead: 251, Age: 5}}, 0)", "[\"a: vacuum due\"]", func() any {
		return inDanger([]Table{{Name: "a", Rows: 1000, Dead: 251, Age: 5}}, 0)
	})
	bbCheck("inDanger([]Table{{Name: \"a\", Rows: 10, Dead: 40, Age: 5}}, 90)", "[\"a: bloated\",\"close the old transaction first\"]", func() any {
		return inDanger([]Table{{Name: "a", Rows: 10, Dead: 40, Age: 5}}, 90)
	})
	bbCheck("inDanger([]Table{{Name: \"big\", Rows: 1_000_000, Dead: 20_000, Age: 600_000_000, Scale: 0.01}}, 5)", "[\"big: vacuum due\",\"big: freeze now\"]", func() any {
		return inDanger([]Table{{Name: "big", Rows: 1_000_000, Dead: 20_000, Age: 600_000_000, Scale: 0.01}}, 5)
	})
	bbCheck("inDanger([]Table{{Name: \"x\", Rows: 100, Dead: 0, Age: 500_000_001}}, 90)", "[\"x: freeze now\"]", func() any {
		return inDanger([]Table{{Name: "x", Rows: 100, Dead: 0, Age: 500_000_001}}, 90)
	})
}
