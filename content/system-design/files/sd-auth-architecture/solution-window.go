// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: How long does the right survive?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-window.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"cmp"
	"slices"
)

type cache struct{ askedAt, seconds int }

type service struct {
	exp   int
	push  int    // 0 means that there is no message
	cache *cache // nil means that the service remembers nothing
}

type window [2]any // seconds and name

func windows(services map[string]service, revokedAt int) []window {
	left := map[string]int{}
	names := []string{}
	for name, s := range services {
		end := s.exp
		if s.push != 0 {
			end = min(end, s.push)
		}
		if s.cache != nil && s.cache.askedAt >= revokedAt {
			end = min(end, revokedAt)
		} else if s.cache != nil {
			end = min(end, s.cache.askedAt+s.cache.seconds)
		}
		left[name] = max(0, end-revokedAt)
		names = append(names, name)
	}
	slices.SortFunc(names, func(a, b string) int { return cmp.Or(cmp.Compare(left[b], left[a]), cmp.Compare(a, b)) })
	out := []window{}
	for _, name := range names {
		out = append(out, window{left[name], name})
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
