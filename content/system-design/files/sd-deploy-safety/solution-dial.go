// 7.3 Changing code and settings safely
// Assignment: The dial of a flag. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-dial.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"crypto/sha256"
	"slices"
)

type rule struct {
	percent       int
	always, never []string
}

// bucket is the number of a user from 0 to 99, ready for use.
func bucket(flag, user string) int {
	rest := 0
	for _, digit := range sha256.Sum256([]byte(flag + ":" + user)) {
		rest = (rest*256 + int(digit)) % 100
	}
	return rest
}

func isOn(flag, user string, settings map[string]rule) bool {
	r, known := settings[flag]
	if !known || slices.Contains(r.never, user) {
		return false
	}
	if slices.Contains(r.always, user) {
		return true
	}
	percent := r.percent
	if percent < 0 || percent > 100 {
		percent = 0
	}
	return bucket(flag, user) < percent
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
	bbCheck("isOn(\"new-checkout\", \"u1\", map[string]rule{\"new-checkout\": {percent: 8}})", "true", func() any {
		return isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 8}})
	})
	bbCheck("isOn(\"new-checkout\", \"u1\", map[string]rule{\"new-checkout\": {percent: 7}})", "false", func() any {
		return isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 7}})
	})
	bbCheck("isOn(\"other\", \"u1\", map[string]rule{\"new-checkout\": {percent: 100}})", "false", func() any {
		return isOn("other", "u1", map[string]rule{"new-checkout": {percent: 100}})
	})
	bbCheck("isOn(\"new-checkout\", \"u3\", map[string]rule{\"new-checkout\": {percent: 0, always: []string{\"u3\"}}})", "true", func() any {
		return isOn("new-checkout", "u3", map[string]rule{"new-checkout": {percent: 0, always: []string{"u3"}}})
	})
	bbCheck("isOn(\"new-checkout\", \"u1\", map[string]rule{\"new-checkout\": {percent: 100, always: []string{\"u1\"}, never: []string{\"u1\"}}})", "false", func() any {
		return isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 100, always: []string{"u1"}, never: []string{"u1"}}})
	})
	bbCheck("isOn(\"new-checkout\", \"u1\", map[string]rule{\"new-checkout\": {percent: 900}})", "false", func() any {
		return isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 900}})
	})
}
