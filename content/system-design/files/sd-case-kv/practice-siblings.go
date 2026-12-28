// 8.11 Design a distributed key value store
// Assignment: Which versions survive. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-siblings.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type version struct {
	seen  []string
	value string
}

func survivors(versions []version) []string {
	// your code here. Import "slices" at the top for slices.Contains and slices.Sort
	return []string{"?"}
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
