// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-parsereq.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "strings"

type Request struct {
	Method, Path, Query string
	Headers             []string // one text for each header, such as "host: s.example", because a map has no order
	Body                string
}

func parseRequest(raw string) Request {
	head, body, _ := strings.Cut(raw, "\r\n\r\n")
	lines := strings.Split(head, "\r\n")
	first := strings.Split(lines[0], " ")
	path, query, _ := strings.Cut(first[1], "?")
	var headers []string
	for _, line := range lines[1:] {
		name, value, _ := strings.Cut(line, ":")
		headers = append(headers, strings.ToLower(strings.TrimSpace(name))+": "+strings.TrimSpace(value))
	}
	return Request{Method: first[0], Path: path, Query: query, Headers: headers, Body: body}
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
	bbCheck("parseRequest(\"GET /a?x=1 HTTP/1.1\\r\\nHost: s.example\\r\\n\\r\\n\")", "{\"Method\":\"GET\",\"Path\":\"/a\",\"Query\":\"x=1\",\"Headers\":[\"host: s.example\"],\"Body\":\"\"}", func() any {
		return parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")
	})
	bbCheck("parseRequest(\"POST /orders HTTP/1.1\\r\\nHost: s\\r\\nContent-Type: text/plain\\r\\n\\r\\ntwo pizzas\")", "{\"Method\":\"POST\",\"Path\":\"/orders\",\"Query\":\"\",\"Headers\":[\"host: s\",\"content-type: text/plain\"],\"Body\":\"two pizzas\"}", func() any {
		return parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")
	})
	bbCheck("parseRequest(\"DELETE /x HTTP/1.1\\r\\nX-Id:   7  \\r\\n\\r\\n\").Headers", "[\"x-id: 7\"]", func() any {
		return parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").Headers
	})
}
