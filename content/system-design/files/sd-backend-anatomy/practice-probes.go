// 6.6 Anatomy of a production service
// Assignment: What to answer to the doctor. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-probes.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type state struct{ started, stuck, database, leaving bool }

func probe(kind string, s state) int {
	// your code here
	return 0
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
	bbCheck("probe(\"live\", state{started: true})", "200", func() any {
		return probe("live", state{started: true})
	})
	bbCheck("probe(\"live\", state{started: true, stuck: true, database: true})", "503", func() any {
		return probe("live", state{started: true, stuck: true, database: true})
	})
	bbCheck("probe(\"ready\", state{database: true})", "503", func() any {
		return probe("ready", state{database: true})
	})
	bbCheck("probe(\"ready\", state{started: true})", "200", func() any {
		return probe("ready", state{started: true})
	})
	bbCheck("probe(\"ready\", state{started: true, database: true, leaving: true})", "503", func() any {
		return probe("ready", state{started: true, database: true, leaving: true})
	})
}
