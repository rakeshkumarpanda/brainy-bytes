// 8.1 URL shortener and pastebin
// Assignment: Numbers to codes and back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-base62.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

const letters = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

func encode(n int) string {
	// your code here
	return ""
}

// decode returns a pointer, because nil can then stand for None. &n is a pointer to the number n.
func decode(code string) *int {
	n := -1
	// your code here
	return &n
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
	bbCheck("encode(125)", "\"21\"", func() any {
		return encode(125)
	})
	bbCheck("encode(0)", "\"0\"", func() any {
		return encode(0)
	})
	bbCheck("decode(\"21\")", "125", func() any {
		return decode("21")
	})
	bbCheck("bool(*decode(encode(6000000000)) == 6000000000)", "true", func() any {
		return bool(*decode(encode(6000000000)) == 6000000000)
	})
	bbCheck("decode(\"a-b\")", "null", func() any {
		return decode("a-b")
	})
	bbCheck("decode(\"\")", "null", func() any {
		return decode("")
	})
}
