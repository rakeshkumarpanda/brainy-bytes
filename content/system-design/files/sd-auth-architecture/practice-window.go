// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: How long does the right survive?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-window.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type cache struct{ askedAt, seconds int }

type service struct {
	exp   int
	push  int    // 0 means that there is no message
	cache *cache // nil means that the service remembers nothing
}

type window [2]any // seconds and name

func windows(services map[string]service, revokedAt int) []window {
	// your code here
	return []window{{-1, "?"}}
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
	bbCheck("windows(map[string]service{\"orders\": {exp: 600}, \"mail\": {exp: 600, push: 102}}, 100)", "[[500,\"orders\"],[2,\"mail\"]]", func() any {
		return windows(map[string]service{"orders": {exp: 600}, "mail": {exp: 600, push: 102}}, 100)
	})
	bbCheck("windows(map[string]service{\"a\": {exp: 600, cache: &cache{90, 30}}, \"b\": {exp: 110, cache: &cache{90, 30}}}, 100)", "[[20,\"a\"],[10,\"b\"]]", func() any {
		return windows(map[string]service{"a": {exp: 600, cache: &cache{90, 30}}, "b": {exp: 110, cache: &cache{90, 30}}}, 100)
	})
	bbCheck("windows(map[string]service{\"a\": {exp: 600, cache: &cache{100, 30}}, \"b\": {exp: 50}}, 100)", "[[0,\"a\"],[0,\"b\"]]", func() any {
		return windows(map[string]service{"a": {exp: 600, cache: &cache{100, 30}}, "b": {exp: 50}}, 100)
	})
	bbCheck("windows(map[string]service{\"a\": {exp: 600, cache: &cache{20, 30}}}, 100)", "[[0,\"a\"]]", func() any {
		return windows(map[string]service{"a": {exp: 600, cache: &cache{20, 30}}}, 100)
	})
	bbCheck("windows(map[string]service{}, 5)", "[]", func() any {
		return windows(map[string]service{}, 5)
	})
}
