// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: A saga that reports every call. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-saga.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type step struct {
	name  string
	ok    bool
	tries int // 0 means that there is no undo
}

func saga(steps []step) []string {
	calls := []string{}
	for i, s := range steps {
		calls = append(calls, "do "+s.name)
		if s.ok {
			continue
		}
		for i--; i >= 0; i-- {
			old := steps[i]
			if old.tries == 0 {
				calls = append(calls, "person "+old.name)
			}
			for range old.tries {
				calls = append(calls, "undo "+old.name)
			}
		}
		return calls
	}
	return calls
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
	bbCheck("saga([]step{{\"flight\", true, 1}, {\"hotel\", true, 1}})", "[\"do flight\",\"do hotel\"]", func() any {
		return saga([]step{{"flight", true, 1}, {"hotel", true, 1}})
	})
	bbCheck("saga([]step{{\"flight\", true, 1}, {\"hotel\", true, 2}, {\"car\", false, 1}})", "[\"do flight\",\"do hotel\",\"do car\",\"undo hotel\",\"undo hotel\",\"undo flight\"]", func() any {
		return saga([]step{{"flight", true, 1}, {"hotel", true, 2}, {"car", false, 1}})
	})
	bbCheck("saga([]step{{\"mail\", true, 0}, {\"car\", false, 1}})", "[\"do mail\",\"do car\",\"person mail\"]", func() any {
		return saga([]step{{"mail", true, 0}, {"car", false, 1}})
	})
	bbCheck("saga([]step{{\"flight\", false, 3}, {\"hotel\", true, 1}})", "[\"do flight\"]", func() any {
		return saga([]step{{"flight", false, 3}, {"hotel", true, 1}})
	})
	bbCheck("saga(nil)", "[]", func() any {
		return saga(nil)
	})
	bbCheck("saga([]step{{\"a\", true, 1}, {\"b\", true, 0}, {\"c\", true, 1}, {\"d\", false, 0}})", "[\"do a\",\"do b\",\"do c\",\"do d\",\"undo c\",\"person b\",\"undo a\"]", func() any {
		return saga([]step{{"a", true, 1}, {"b", true, 0}, {"c", true, 1}, {"d", false, 0}})
	})
}
