// 3.4 Encoding and schema evolution
// Assignment: Find the changes that break a reader. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-evolve.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type field map[string]any // "type" and, if there is one, "default"
type schema map[string]field

func breaks(writer, reader schema) []string {
	// your code here
	return nil
}

func mode(old, fresh schema) string {
	// your code here
	return "NONE"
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
	bbCheck("breaks(schema{\"id\": {\"type\": \"int\"}}, schema{\"id\": {\"type\": \"int\"}, \"city\": {\"type\": \"string\"}, \"age\": {\"type\": \"int\"}})", "[\"age\",\"city\"]", func() any {
		return breaks(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "city": {"type": "string"}, "age": {"type": "int"}})
	})
	bbCheck("breaks(schema{\"id\": {\"type\": \"int\"}}, schema{\"id\": {\"type\": \"string\"}, \"city\": {\"type\": \"string\", \"default\": nil}})", "[\"id\"]", func() any {
		return breaks(schema{"id": {"type": "int"}}, schema{"id": {"type": "string"}, "city": {"type": "string", "default": nil}})
	})
	bbCheck("mode(schema{\"id\": {\"type\": \"int\"}}, schema{\"id\": {\"type\": \"int\"}, \"city\": {\"type\": \"string\", \"default\": \"\"}})", "\"FULL\"", func() any {
		return mode(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "city": {"type": "string", "default": ""}})
	})
	bbCheck("mode(schema{\"id\": {\"type\": \"int\"}, \"mail\": {\"type\": \"string\"}}, schema{\"id\": {\"type\": \"int\"}})", "\"BACKWARD\"", func() any {
		return mode(schema{"id": {"type": "int"}, "mail": {"type": "string"}}, schema{"id": {"type": "int"}})
	})
	bbCheck("mode(schema{\"id\": {\"type\": \"int\"}}, schema{\"id\": {\"type\": \"int\"}, \"mail\": {\"type\": \"string\"}})", "\"FORWARD\"", func() any {
		return mode(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "mail": {"type": "string"}})
	})
	bbCheck("mode(schema{\"name\": {\"type\": \"string\"}}, schema{\"full_name\": {\"type\": \"string\"}})", "\"NONE\"", func() any {
		return mode(schema{"name": {"type": "string"}}, schema{"full_name": {"type": "string"}})
	})
}
