// 8.11 Design a distributed key value store
// Assignment: Which versions survive. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-siblings.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type version struct {
	seen  []string
	value string
}

// inside says whether other has seen everything that v has seen.
func inside(v, other version) bool {
	for _, name := range v.seen {
		if !slices.Contains(other.seen, name) {
			return false
		}
	}
	return true
}

func survivors(versions []version) []string {
	values := []string{}
	for i, v := range versions {
		keep := true
		for j, other := range versions {
			more := len(other.seen) > len(v.seen)
			twin := len(other.seen) == len(v.seen) && j < i // the same version came before
			if inside(v, other) && (more || twin) {
				keep = false
			}
		}
		if keep {
			values = append(values, v.value)
		}
	}
	slices.Sort(values)
	return values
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
	bbCheck("survivors([]version{{[]string{\"C1\"}, \"tea\"}, {[]string{\"C1\", \"C2\"}, \"tea milk\"}, {[]string{\"C1\", \"C3\"}, \"tea salt\"}})", "[\"tea milk\",\"tea salt\"]", func() any {
		return survivors([]version{{[]string{"C1"}, "tea"}, {[]string{"C1", "C2"}, "tea milk"}, {[]string{"C1", "C3"}, "tea salt"}})
	})
	bbCheck("survivors([]version{{[]string{\"C1\", \"C2\"}, \"tea milk\"}, {[]string{\"C1\", \"C2\", \"C3\", \"C4\"}, \"all\"}, {[]string{\"C3\", \"C1\"}, \"tea salt\"}})", "[\"all\"]", func() any {
		return survivors([]version{{[]string{"C1", "C2"}, "tea milk"}, {[]string{"C1", "C2", "C3", "C4"}, "all"}, {[]string{"C3", "C1"}, "tea salt"}})
	})
	bbCheck("survivors([]version{{[]string{\"A1\"}, \"x\"}, {[]string{\"A1\"}, \"x\"}})", "[\"x\"]", func() any {
		return survivors([]version{{[]string{"A1"}, "x"}, {[]string{"A1"}, "x"}})
	})
	bbCheck("survivors([]version{{[]string{\"A1\"}, \"x\"}, {[]string{\"B1\"}, \"a\"}})", "[\"a\",\"x\"]", func() any {
		return survivors([]version{{[]string{"A1"}, "x"}, {[]string{"B1"}, "a"}})
	})
	bbCheck("survivors([]version{})", "[]", func() any {
		return survivors([]version{})
	})
}
