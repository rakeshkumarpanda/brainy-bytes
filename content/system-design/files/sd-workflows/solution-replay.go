// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: Replay a journal. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-replay.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "maps"

// all puts the three results of run into one list, so that the tests can print them.
func all(calls []string, journal map[int]string, end string) []any { return []any{calls, journal, end} }

// run goes through the program. crash is 0 when the worker does not die.
func run(program []string, journal map[int]string, crash int) (calls []string, notes map[int]string, end string) {
	calls, notes = []string{}, maps.Clone(journal)
	for i, name := range program {
		nr := i + 1
		if old, known := notes[nr]; known {
			if old != name {
				return calls, notes, "mismatch"
			}
			continue
		}
		calls = append(calls, name)
		if nr == crash {
			return calls, notes, "dead"
		}
		notes[nr] = name
	}
	return calls, notes, "done"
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
	bbCheck("all(run([]string{\"a\", \"b\"}, map[int]string{}, 0))", "[[\"a\",\"b\"],{\"1\":\"a\",\"2\":\"b\"},\"done\"]", func() any {
		return all(run([]string{"a", "b"}, map[int]string{}, 0))
	})
	bbCheck("all(run([]string{\"a\", \"b\", \"c\"}, map[int]string{}, 2))", "[[\"a\",\"b\"],{\"1\":\"a\"},\"dead\"]", func() any {
		return all(run([]string{"a", "b", "c"}, map[int]string{}, 2))
	})
	bbCheck("all(run([]string{\"a\", \"b\", \"c\"}, map[int]string{1: \"a\"}, 0))", "[[\"b\",\"c\"],{\"1\":\"a\",\"2\":\"b\",\"3\":\"c\"},\"done\"]", func() any {
		return all(run([]string{"a", "b", "c"}, map[int]string{1: "a"}, 0))
	})
	bbCheck("all(run([]string{\"x\", \"a\", \"b\"}, map[int]string{1: \"a\"}, 0))", "[[],{\"1\":\"a\"},\"mismatch\"]", func() any {
		return all(run([]string{"x", "a", "b"}, map[int]string{1: "a"}, 0))
	})
	bbCheck("all(run([]string{\"a\", \"b\"}, map[int]string{1: \"a\", 2: \"b\"}, 1))", "[[],{\"1\":\"a\",\"2\":\"b\"},\"done\"]", func() any {
		return all(run([]string{"a", "b"}, map[int]string{1: "a", 2: "b"}, 1))
	})
}
