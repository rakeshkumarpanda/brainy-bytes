// 2.3 CDNs and the edge
// Assignment: Build a clean cache key. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-cleankey.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Param struct{ Name, Value string }

func cacheKey(path string, params []Param, language string, allowed []string) string {
	// your code here
	return ""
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
	bbCheck("cacheKey(\"/shoes\", []Param{{\"size\", \"42\"}, {\"utm\", \"mail\"}, {\"color\", \"red\"}}, \"de-AT,de\", []string{\"size\", \"color\"})", "\"/shoes?color=red&size=42|de\"", func() any {
		return cacheKey("/shoes", []Param{{"size", "42"}, {"utm", "mail"}, {"color", "red"}}, "de-AT,de", []string{"size", "color"})
	})
	bbCheck("cacheKey(\"/shoes\", []Param{{\"utm\", \"x\"}}, \"EN-us\", []string{\"size\"})", "\"/shoes|en\"", func() any {
		return cacheKey("/shoes", []Param{{"utm", "x"}}, "EN-us", []string{"size"})
	})
	bbCheck("cacheKey(\"/\", []Param{}, \"ja\", []string{})", "\"/|en\"", func() any {
		return cacheKey("/", []Param{}, "ja", []string{})
	})
}
