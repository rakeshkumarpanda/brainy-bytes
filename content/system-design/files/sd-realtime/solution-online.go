// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-online.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"maps"
	"slices"
)

type sign struct {
	second         int
	person, device string
}

type count [2]any // the person and the number of devices, for example count{"asha", 2}

type device struct{ person, name string }

func online(signs []sign, now, patience int) []count {
	last := map[device]int{}
	for _, s := range signs {
		if s.second <= now {
			key := device{s.person, s.device}
			last[key] = max(last[key], s.second)
		}
	}
	devices := map[string]int{}
	for key, second := range last {
		if now-second < patience {
			devices[key.person]++
		}
	}
	result := []count{} // an empty slice and not nil, so the result is [] when nobody is online
	for _, person := range slices.Sorted(maps.Keys(devices)) {
		result = append(result, count{person, devices[person]})
	}
	return result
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
