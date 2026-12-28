// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Can this change go live?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-guard.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type contract struct {
	request map[string]bool   // field name -> is it required?
	answer  map[string]string // field name -> its type
}

func breaks(before, after contract) []string {
	bad := []string{} // an empty slice and not nil, so the result is [] when nothing breaks
	// your code here
	return append(bad, "?")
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
	bbCheck("breaks(contract{map[string]bool{\"a\": true}, map[string]string{\"x\": \"int\"}}, contract{map[string]bool{\"a\": true}, map[string]string{\"x\": \"int\", \"y\": \"int\"}})", "[]", func() any {
		return breaks(contract{map[string]bool{"a": true}, map[string]string{"x": "int"}}, contract{map[string]bool{"a": true}, map[string]string{"x": "int", "y": "int"}})
	})
	bbCheck("breaks(contract{map[string]bool{\"a\": true}, map[string]string{\"x\": \"int\"}}, contract{map[string]bool{\"a\": true, \"b\": true, \"c\": false}, map[string]string{\"x\": \"text\"}})", "[\"b\",\"x\"]", func() any {
		return breaks(contract{map[string]bool{"a": true}, map[string]string{"x": "int"}}, contract{map[string]bool{"a": true, "b": true, "c": false}, map[string]string{"x": "text"}})
	})
	bbCheck("breaks(contract{map[string]bool{\"a\": false}, map[string]string{\"x\": \"int\", \"z\": \"int\"}}, contract{map[string]bool{\"a\": true}, map[string]string{\"x\": \"int\"}})", "[\"a\",\"z\"]", func() any {
		return breaks(contract{map[string]bool{"a": false}, map[string]string{"x": "int", "z": "int"}}, contract{map[string]bool{"a": true}, map[string]string{"x": "int"}})
	})
	bbCheck("breaks(contract{map[string]bool{\"a\": true}, nil}, contract{nil, nil})", "[]", func() any {
		return breaks(contract{map[string]bool{"a": true}, nil}, contract{nil, nil})
	})
	bbCheck("breaks(contract{nil, map[string]string{\"n\": \"int\"}}, contract{map[string]bool{\"n\": true}, nil})", "[\"n\"]", func() any {
		return breaks(contract{nil, map[string]string{"n": "int"}}, contract{map[string]bool{"n": true}, nil})
	})
}
