// 8.13 Object oriented design and patterns
// Assignment: Put the wrappers on in the given order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-wrappers.go.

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

func withLog(inner Service, log *[]string) Service {
	return func(key string) (string, error) {
		*log = append(*log, key)
		return inner(key)
	}
}

func withCache(inner Service) Service {
	kept := map[string]string{}
	return func(key string) (string, error) {
		if value, ok := kept[key]; ok {
			return value, nil
		}
		value, err := inner(key)
		if err == nil {
			kept[key] = value
		}
		return value, err
	}
}

func withRetry(inner Service) Service {
	return func(key string) (string, error) {
		for n := 1; ; n++ {
			value, err := inner(key)
			if err == nil || n == 3 {
				return value, err
			}
		}
	}
}

// wrap writes the keys to *log.
func wrap(service Service, names []string, log *[]string) Service {
	for i := len(names) - 1; i >= 0; i-- { // begin with the innermost wrapper
		switch names[i] {
		case "log":
			service = withLog(service, log)
		case "cache":
			service = withCache(service)
		case "retry":
			service = withRetry(service)
		}
	}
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
