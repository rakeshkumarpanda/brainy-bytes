// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-seats.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type event struct {
	minute    int
	kind, who string
}

func seats(events []event, length int) []bool {
	state, holder, until := "free", "", 0
	answers := []bool{}
	for _, e := range events {
		ok := false
		if e.kind == "hold" && (state == "free" || state == "held" && e.minute >= until) {
			state, holder, until, ok = "held", e.who, e.minute+length, true
		} else if e.kind == "pay" && state == "held" && holder == e.who && e.minute < until {
			state, ok = "sold", true
		}
		answers = append(answers, ok)
	}
	return answers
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
	bbCheck("seats([]event{{0, \"hold\", \"A\"}, {5, \"hold\", \"B\"}, {8, \"pay\", \"A\"}, {20, \"hold\", \"B\"}}, 10)", "[true,false,true,false]", func() any {
		return seats([]event{{0, "hold", "A"}, {5, "hold", "B"}, {8, "pay", "A"}, {20, "hold", "B"}}, 10)
	})
	bbCheck("seats([]event{{0, \"hold\", \"A\"}, {10, \"hold\", \"B\"}, {12, \"pay\", \"A\"}, {13, \"pay\", \"B\"}}, 10)", "[true,true,false,true]", func() any {
		return seats([]event{{0, "hold", "A"}, {10, "hold", "B"}, {12, "pay", "A"}, {13, "pay", "B"}}, 10)
	})
	bbCheck("seats([]event{{0, \"hold\", \"A\"}, {12, \"pay\", \"A\"}}, 10)", "[true,false]", func() any {
		return seats([]event{{0, "hold", "A"}, {12, "pay", "A"}}, 10)
	})
	bbCheck("seats([]event{}, 10)", "[]", func() any {
		return seats([]event{}, 10)
	})
}
