// 7.4 Changing data while the system runs
// Assignment: Find the rows that differ. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ranges.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "fmt"

type table map[int]string

// both puts the two results of differing into one list, so that the tests can print them.
func both(ids []int, compared int) []any { return []any{append([]int{}, ids...), compared} }

// numbered is used by the last test: the rows from 0 up to end, without one of them.
func numbered(end, without int) table {
	t := table{}
	for n := range end {
		if n != without {
			t[n] = fmt.Sprint("row ", n)
		}
	}
	return t
}

func equal(old, fresh table, low, high int) bool {
	for n := low; n < high; n++ {
		if old[n] != fresh[n] {
			return false
		}
	}
	return true
}

func differing(old, fresh table, low, high int) (ids []int, compared int) {
	if equal(old, fresh, low, high) {
		return nil, 1
	}
	if high-low == 1 {
		return []int{low}, 1
	}
	middle := (low + high) / 2
	left, a := differing(old, fresh, low, middle)
	right, b := differing(old, fresh, middle, high)
	return append(left, right...), a + b + 1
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
	bbCheck("both(differing(table{1: \"a\"}, table{1: \"a\"}, 0, 8))", "[[],1]", func() any {
		return both(differing(table{1: "a"}, table{1: "a"}, 0, 8))
	})
	bbCheck("both(differing(table{1: \"a\"}, table{1: \"b\"}, 0, 8))", "[[1],7]", func() any {
		return both(differing(table{1: "a"}, table{1: "b"}, 0, 8))
	})
	bbCheck("both(differing(table{}, table{5: \"x\", 6: \"y\"}, 0, 8))", "[[5,6],9]", func() any {
		return both(differing(table{}, table{5: "x", 6: "y"}, 0, 8))
	})
	bbCheck("both(differing(table{3: \"a\"}, table{}, 3, 4))", "[[3],1]", func() any {
		return both(differing(table{3: "a"}, table{}, 3, 4))
	})
	bbCheck("both(differing(numbered(1024, -1), numbered(1024, 700), 0, 1024))", "[[700],21]", func() any {
		return both(differing(numbered(1024, -1), numbered(1024, 700), 0, 1024))
	})
}
