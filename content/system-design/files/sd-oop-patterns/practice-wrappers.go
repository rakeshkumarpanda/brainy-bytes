// 8.13 Object oriented design and patterns
// Assignment: Put the wrappers on in the given order. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-wrappers.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"errors"
	"strings"
)

// Service returns a value or an error.
type Service func(key string) (string, error)

// wrap writes the keys to *log.
func wrap(service Service, names []string, log *[]string) Service {
	// your code here
	return service
}

func trial(names []string, failures int, keys []string) []any {
	calls, log, answers := 0, []string{}, []string{}
	service := func(key string) (string, error) {
		calls++
		if calls <= failures {
			return "", errors.New("no answer")
		}
		return strings.ToUpper(key), nil
	}
	f := wrap(service, names, &log)
	for _, key := range keys {
		answer, err := f(key)
		if err != nil {
			answer = "error"
		}
		answers = append(answers, answer)
	}
	return []any{answers, log, calls}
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
	bbCheck("trial([]string{\"log\", \"cache\", \"retry\"}, 2, []string{\"a\", \"a\", \"b\"})", "[[\"A\",\"A\",\"B\"],[\"a\",\"a\",\"b\"],4]", func() any {
		return trial([]string{"log", "cache", "retry"}, 2, []string{"a", "a", "b"})
	})
	bbCheck("trial([]string{\"cache\", \"retry\", \"log\"}, 2, []string{\"a\", \"a\", \"b\"})", "[[\"A\",\"A\",\"B\"],[\"a\",\"a\",\"a\",\"b\"],4]", func() any {
		return trial([]string{"cache", "retry", "log"}, 2, []string{"a", "a", "b"})
	})
	bbCheck("trial([]string{\"cache\", \"log\"}, 1, []string{\"a\", \"a\", \"a\"})", "[[\"error\",\"A\",\"A\"],[\"a\",\"a\"],2]", func() any {
		return trial([]string{"cache", "log"}, 1, []string{"a", "a", "a"})
	})
	bbCheck("trial([]string{\"retry\"}, 5, []string{\"a\", \"a\"})", "[[\"error\",\"A\"],[],6]", func() any {
		return trial([]string{"retry"}, 5, []string{"a", "a"})
	})
}
