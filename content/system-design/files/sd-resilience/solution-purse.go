// 6.7 Resilience: when the neighbours are in trouble
// Assignment: A purse for retries. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-purse.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func retries(results string, most, ratio float64) int {
	tokens, allowed := most, 0
	for _, r := range results {
		if r == 's' {
			tokens = min(most, tokens+ratio)
			continue
		}
		tokens = max(0, tokens-1)
		if tokens > most/2 {
			allowed++
		}
	}
	return allowed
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
	bbCheck("retries(\"ssfss\", 10, 0.1)", "1", func() any {
		return retries("ssfss", 10, 0.1)
	})
	bbCheck("retries(\"ffffffff\", 10, 0.1)", "4", func() any {
		return retries("ffffffff", 10, 0.1)
	})
	bbCheck("retries(\"sfsfsfsf\", 4, 1)", "4", func() any {
		return retries("sfsfsfsf", 4, 1)
	})
	bbCheck("retries(\"ffssffssffss\", 4, 0.5)", "1", func() any {
		return retries("ffssffssffss", 4, 0.5)
	})
	bbCheck("retries(\"\", 10, 0.1)", "0", func() any {
		return retries("", 10, 0.1)
	})
}
