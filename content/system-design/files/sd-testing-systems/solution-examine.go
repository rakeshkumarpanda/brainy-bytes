// 6.9 Testing distributed systems
// Assignment: The examiner. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-examine.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"fmt"
	"sort"
	"strings"
)

// answer is "ok", "refused" or "unknown".
type operation struct {
	key    int
	answer string
}

// examine returns the lists lost, invented and double.
func examine(history []operation, final []int) (lost, invented, double []int) {
	count := map[int]int{}
	for _, key := range final {
		count[key]++
	}
	answers := map[int]string{}
	for _, op := range history {
		answers[op.key] = op.answer
		if op.answer == "ok" && count[op.key] == 0 {
			lost = append(lost, op.key)
		}
	}
	for key, times := range count {
		if answers[key] != "ok" && answers[key] != "unknown" {
			invented = append(invented, key)
		}
		if times > 1 {
			double = append(double, key)
		}
	}
	sort.Ints(lost)
	sort.Ints(invented)
	sort.Ints(double)
	return lost, invented, double
}

// show writes the three lists as text for the tests
func show(lost, invented, double []int) string {
	return fmt.Sprintf("{lost: %s, invented: %s, double: %s}", list(lost), list(invented), list(double))
}

func list(numbers []int) string {
	return "[" + strings.Trim(strings.Join(strings.Fields(fmt.Sprint(numbers)), ", "), "[]") + "]"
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
	bbCheck("show(examine([]operation{{1, \"ok\"}, {2, \"unknown\"}, {3, \"ok\"}}, []int{1, 3}))", "\"{lost: [], invented: [], double: []}\"", func() any {
		return show(examine([]operation{{1, "ok"}, {2, "unknown"}, {3, "ok"}}, []int{1, 3}))
	})
	bbCheck("show(examine([]operation{{1, \"ok\"}, {2, \"unknown\"}, {3, \"ok\"}}, []int{1, 2}))", "\"{lost: [3], invented: [], double: []}\"", func() any {
		return show(examine([]operation{{1, "ok"}, {2, "unknown"}, {3, "ok"}}, []int{1, 2}))
	})
	bbCheck("show(examine([]operation{{1, \"refused\"}, {2, \"ok\"}}, []int{1, 2, 2, 9}))", "\"{lost: [], invented: [1, 9], double: [2]}\"", func() any {
		return show(examine([]operation{{1, "refused"}, {2, "ok"}}, []int{1, 2, 2, 9}))
	})
	bbCheck("show(examine([]operation{}, []int{}))", "\"{lost: [], invented: [], double: []}\"", func() any {
		return show(examine([]operation{}, []int{}))
	})
}
