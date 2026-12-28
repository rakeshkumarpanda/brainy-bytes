// 8.1 URL shortener and pastebin
// Assignment: May the browser remember it?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-remember.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"strconv"
	"strings"
)

// keep returns a pointer, because nil can then mean that there is no limit. new(90) makes a pointer to 90.
func keep(status int, cacheControl string) *int {
	var age *int
	for _, part := range strings.Split(strings.ToLower(cacheControl), ",") {
		part = strings.TrimSpace(part)
		if part == "no-store" || part == "no-cache" {
			return new(0)
		}
		if text, ok := strings.CutPrefix(part, "max-age="); ok {
			if seconds, err := strconv.Atoi(text); err == nil {
				age = &seconds
			}
		}
	}
	if age != nil || status == 301 || status == 308 {
		return age // nil if the header says nothing
	}
	return new(0)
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
	bbCheck("keep(301, \"\")", "null", func() any {
		return keep(301, "")
	})
	bbCheck("keep(302, \"\")", "0", func() any {
		return keep(302, "")
	})
	bbCheck("keep(302, \"private, max-age=90\")", "90", func() any {
		return keep(302, "private, max-age=90")
	})
	bbCheck("keep(301, \"no-store\")", "0", func() any {
		return keep(301, "no-store")
	})
	bbCheck("keep(308, \"max-age=0\")", "0", func() any {
		return keep(308, "max-age=0")
	})
	bbCheck("keep(301, \"Public, Max-Age=60\")", "60", func() any {
		return keep(301, "Public, Max-Age=60")
	})
}
