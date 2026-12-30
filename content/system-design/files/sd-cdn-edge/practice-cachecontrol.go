// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-cachecontrol.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func edgeTTL(header string) int {
	// your code here
	return -1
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
	bbCheck("edgeTTL(\"public, max-age=10, s-maxage=60\")", "60", func() any {
		return edgeTTL("public, max-age=10, s-maxage=60")
	})
	bbCheck("edgeTTL(\"Max-Age=300\")", "300", func() any {
		return edgeTTL("Max-Age=300")
	})
	bbCheck("edgeTTL(\"private, max-age=600\")", "0", func() any {
		return edgeTTL("private, max-age=600")
	})
	bbCheck("edgeTTL(\"max-age=60, no-cache\")", "0", func() any {
		return edgeTTL("max-age=60, no-cache")
	})
	bbCheck("edgeTTL(\"\")", "0", func() any {
		return edgeTTL("")
	})
}
