// 1.2 Networking that changes designs
// Assignment: Time to first byte. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-ttfbfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func ttfb(stack string, rtt, serverMs int) int {
	// your code here
	return 0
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
	bbCheck("ttfb(\"tls12\", 100, 20)", "420", func() any {
		return ttfb("tls12", 100, 20)
	})
	bbCheck("ttfb(\"tls13\", 80, 20)", "260", func() any {
		return ttfb("tls13", 80, 20)
	})
	bbCheck("ttfb(\"quic\", 50, 0)", "100", func() any {
		return ttfb("quic", 50, 0)
	})
	bbCheck("ttfb(\"0rtt\", 80, 20)", "100", func() any {
		return ttfb("0rtt", 80, 20)
	})
}
