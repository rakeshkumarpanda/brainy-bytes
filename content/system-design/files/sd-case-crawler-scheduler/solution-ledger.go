// 8.9 Design a web crawler and a job scheduler
// Assignment: Which result counts. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ledger.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type event struct {
	second       int
	what, worker string
}

// both puts the two results of ledger into one list, so that the tests can print them.
// The name is empty if nobody finished, and the tests print it as null.
func both(done string, loans int) []any {
	if done == "" {
		return []any{nil, loans}
	}
	return []any{done, loans}
}

func ledger(events []event, lease int) (done string, loans int) {
	holder, until := "", 0
	for _, e := range events {
		switch {
		case e.what == "take" && (holder == "" || e.second >= until):
			holder, until = e.worker, e.second+lease
			loans++
		case e.what == "finish" && e.worker == holder:
			return holder, loans // nothing changes after this
		}
	}
	return "", loans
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
	bbCheck("both(ledger([]event{{0, \"take\", \"A\"}, {70, \"take\", \"B\"}, {90, \"finish\", \"B\"}, {95, \"finish\", \"A\"}}, 60))", "[\"B\",2]", func() any {
		return both(ledger([]event{{0, "take", "A"}, {70, "take", "B"}, {90, "finish", "B"}, {95, "finish", "A"}}, 60))
	})
	bbCheck("both(ledger([]event{{0, \"take\", \"A\"}, {30, \"take\", \"B\"}, {50, \"finish\", \"A\"}}, 60))", "[\"A\",1]", func() any {
		return both(ledger([]event{{0, "take", "A"}, {30, "take", "B"}, {50, "finish", "A"}}, 60))
	})
	bbCheck("both(ledger([]event{{0, \"take\", \"A\"}, {60, \"take\", \"B\"}, {61, \"finish\", \"A\"}}, 60))", "[null,2]", func() any {
		return both(ledger([]event{{0, "take", "A"}, {60, "take", "B"}, {61, "finish", "A"}}, 60))
	})
	bbCheck("both(ledger([]event{{0, \"take\", \"A\"}, {80, \"finish\", \"A\"}}, 60))", "[\"A\",1]", func() any {
		return both(ledger([]event{{0, "take", "A"}, {80, "finish", "A"}}, 60))
	})
}
