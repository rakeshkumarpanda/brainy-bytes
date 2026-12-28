// 4.5 Isolation anomalies and distributed transactions
// Assignment: After the crash. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-recover.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

const lost = "lost" // stands for a log that cannot be read

func decide(states []string, log string) string {
	yes := log == "commit" || slices.Contains(states, "committed")
	no := log == "abort" || log == "" || slices.Contains(states, "aborted") || slices.Contains(states, "working")
	switch {
	case yes && no:
		return "broken"
	case yes:
		return "commit"
	case no:
		return "abort"
	default:
		return "wait"
	}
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
	bbCheck("decide([]string{\"yes\", \"yes\"}, \"commit\")", "\"commit\"", func() any {
		return decide([]string{"yes", "yes"}, "commit")
	})
	bbCheck("decide([]string{\"yes\", \"yes\"}, \"\")", "\"abort\"", func() any {
		return decide([]string{"yes", "yes"}, "")
	})
	bbCheck("decide([]string{\"yes\", \"yes\"}, lost)", "\"wait\"", func() any {
		return decide([]string{"yes", "yes"}, lost)
	})
	bbCheck("decide([]string{\"yes\", \"committed\"}, lost)", "\"commit\"", func() any {
		return decide([]string{"yes", "committed"}, lost)
	})
	bbCheck("decide([]string{\"yes\", \"working\"}, lost)", "\"abort\"", func() any {
		return decide([]string{"yes", "working"}, lost)
	})
	bbCheck("decide([]string{\"yes\", \"aborted\"}, lost)", "\"abort\"", func() any {
		return decide([]string{"yes", "aborted"}, lost)
	})
	bbCheck("decide([]string{\"committed\", \"aborted\"}, lost)", "\"broken\"", func() any {
		return decide([]string{"committed", "aborted"}, lost)
	})
	bbCheck("decide([]string{\"committed\", \"yes\"}, \"\")", "\"broken\"", func() any {
		return decide([]string{"committed", "yes"}, "")
	})
	bbCheck("decide([]string{\"working\", \"yes\"}, \"commit\")", "\"broken\"", func() any {
		return decide([]string{"working", "yes"}, "commit")
	})
}
