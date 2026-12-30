// 8.5 Design nearby search and ride hailing
// Assignment: A trip that refuses nonsense. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-trip.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// both puts the two results of trip into one list, so that the tests can print them.
func both(state string, refused int) []any { return []any{state, refused} }

var steps = map[string]map[string]string{
	"asked":    {"offer": "offered", "cancel": "cancelled"},
	"offered":  {"accept": "accepted", "decline": "asked", "timeout": "asked", "cancel": "cancelled"},
	"accepted": {"arrive": "waiting", "cancel": "cancelled"},
	"waiting":  {"start": "driving", "cancel": "cancelled"},
	"driving":  {"finish": "finished"},
}

func trip(messages ...string) (state string, refused int) {
	state = "asked"
	for _, message := range messages {
		if next, ok := steps[state][message]; ok {
			state = next
		} else {
			refused++
		}
	}
	return state, refused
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
	bbCheck("both(trip(\"offer\", \"accept\", \"arrive\", \"start\", \"finish\"))", "[\"finished\",0]", func() any {
		return both(trip("offer", "accept", "arrive", "start", "finish"))
	})
	bbCheck("both(trip(\"offer\", \"cancel\", \"accept\"))", "[\"cancelled\",1]", func() any {
		return both(trip("offer", "cancel", "accept"))
	})
	bbCheck("both(trip(\"offer\", \"timeout\", \"accept\", \"offer\", \"accept\", \"accept\"))", "[\"accepted\",2]", func() any {
		return both(trip("offer", "timeout", "accept", "offer", "accept", "accept"))
	})
	bbCheck("both(trip(\"offer\", \"accept\", \"arrive\", \"start\", \"cancel\"))", "[\"driving\",1]", func() any {
		return both(trip("offer", "accept", "arrive", "start", "cancel"))
	})
}
