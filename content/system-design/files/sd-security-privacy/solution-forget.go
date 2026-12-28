// 7.8 Security and privacy architecture
// Assignment: Plan the deletion of one person. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-forget.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type place struct {
	name                 string
	canChange, encrypted bool
}

type action [2]string // the name of the place and what is done there

func plan(places []place, keyBackupDays int) (actions []action, days int) {
	actions = []action{}
	for _, p := range places {
		what := "wait"
		if p.canChange {
			what = "delete"
		} else if p.encrypted {
			what = "shred"
			days = keyBackupDays
		}
		actions = append(actions, action{p.name, what})
	}
	return actions, days
}

// both puts the two results into one list, so that a test can compare them.
func both(actions []action, days int) []any { return []any{actions, days} }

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
	bbCheck("both(plan([]place{{\"database\", true, true}, {\"event log\", false, true}, {\"search\", true, false}, {\"old archive\", false, false}}, 7))", "[[[\"database\",\"delete\"],[\"event log\",\"shred\"],[\"search\",\"delete\"],[\"old archive\",\"wait\"]],7]", func() any {
		return both(plan([]place{{"database", true, true}, {"event log", false, true}, {"search", true, false}, {"old archive", false, false}}, 7))
	})
	bbCheck("both(plan([]place{{\"database\", true, false}}, 7))", "[[[\"database\",\"delete\"]],0]", func() any {
		return both(plan([]place{{"database", true, false}}, 7))
	})
	bbCheck("both(plan(nil, 7))", "[[],0]", func() any {
		return both(plan(nil, 7))
	})
	bbCheck("both(plan([]place{{\"backup\", false, true}}, 0))", "[[[\"backup\",\"shred\"]],0]", func() any {
		return both(plan([]place{{"backup", false, true}}, 0))
	})
}
