// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-online.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type sign struct {
	second         int
	person, device string
}

type count [2]any // the person and the number of devices, for example count{"asha", 2}

func online(signs []sign, now, patience int) []count {
	result := []count{} // an empty slice and not nil, so the result is [] when nobody is online
	// your code here
	return append(result, count{"?", 0})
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
	bbCheck("online([]sign{{0, \"asha\", \"phone\"}, {5, \"asha\", \"laptop\"}, {5, \"ben\", \"phone\"}}, 10, 25)", "[[\"asha\",2],[\"ben\",1]]", func() any {
		return online([]sign{{0, "asha", "phone"}, {5, "asha", "laptop"}, {5, "ben", "phone"}}, 10, 25)
	})
	bbCheck("online([]sign{{0, \"asha\", \"phone\"}, {20, \"asha\", \"laptop\"}, {5, \"ben\", \"phone\"}}, 30, 25)", "[[\"asha\",1]]", func() any {
		return online([]sign{{0, "asha", "phone"}, {20, "asha", "laptop"}, {5, "ben", "phone"}}, 30, 25)
	})
	bbCheck("online([]sign{{20, \"ben\", \"phone\"}, {0, \"ben\", \"phone\"}}, 30, 25)", "[[\"ben\",1]]", func() any {
		return online([]sign{{20, "ben", "phone"}, {0, "ben", "phone"}}, 30, 25)
	})
	bbCheck("online([]sign{{50, \"ben\", \"phone\"}}, 30, 25)", "[]", func() any {
		return online([]sign{{50, "ben", "phone"}}, 30, 25)
	})
	bbCheck("online([]sign{}, 30, 25)", "[]", func() any {
		return online([]sign{}, 30, 25)
	})
}
