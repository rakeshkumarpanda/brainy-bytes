// 6.8 Monolith to microservices and back
// Assignment: Which program does the customer meet. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-door.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func route(path string, user int, plan map[string]int) string {
	// strings.HasPrefix tells whether a beginning fits.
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
	bbCheck("route(\"/price/7\", 105, map[string]int{\"/price\": 10})", "\"new\"", func() any {
		return route("/price/7", 105, map[string]int{"/price": 10})
	})
	bbCheck("route(\"/price/7\", 110, map[string]int{\"/price\": 10})", "\"old\"", func() any {
		return route("/price/7", 110, map[string]int{"/price": 10})
	})
	bbCheck("route(\"/price/students\", 5, map[string]int{\"/price\": 100, \"/price/students\": 0})", "\"old\"", func() any {
		return route("/price/students", 5, map[string]int{"/price": 100, "/price/students": 0})
	})
	bbCheck("route(\"/basket\", 5, map[string]int{\"/price\": 100})", "\"old\"", func() any {
		return route("/basket", 5, map[string]int{"/price": 100})
	})
	bbCheck("route(\"/basket\", 99, map[string]int{\"/\": 100})", "\"new\"", func() any {
		return route("/basket", 99, map[string]int{"/": 100})
	})
}
