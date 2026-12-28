// 7.4 Changing data while the system runs
// Assignment: One portion of a backfill. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-portion.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type row struct {
	id   int
	name string
	full string // empty if nothing is there yet
}

// both puts the two results of portion into one list, so that the tests can print them.
// The last bookmark is 0 if there are no more rows, and the tests print it as null.
func both(filled, last int) []any {
	if last == 0 {
		return []any{filled, nil}
	}
	return []any{filled, last}
}

func portion(rows []row, last, size int) (filled, newLast int) {
	for i := range rows {
		if rows[i].id <= last || size == 0 {
			continue
		}
		if rows[i].full == "" {
			rows[i].full = rows[i].name
			filled++
		}
		newLast = rows[i].id
		size--
	}
	return filled, newLast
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
	bbCheck("both(portion([]row{{1, \"a\", \"\"}, {4, \"b\", \"\"}, {9, \"c\", \"\"}}, 0, 2))", "[2,4]", func() any {
		return both(portion([]row{{1, "a", ""}, {4, "b", ""}, {9, "c", ""}}, 0, 2))
	})
	bbCheck("both(portion([]row{{1, \"a\", \"A new\"}, {4, \"b\", \"\"}}, 0, 2))", "[1,4]", func() any {
		return both(portion([]row{{1, "a", "A new"}, {4, "b", ""}}, 0, 2))
	})
	bbCheck("both(portion([]row{{1, \"a\", \"x\"}, {4, \"b\", \"y\"}, {9, \"c\", \"\"}}, 0, 2))", "[0,4]", func() any {
		return both(portion([]row{{1, "a", "x"}, {4, "b", "y"}, {9, "c", ""}}, 0, 2))
	})
	bbCheck("both(portion([]row{{1, \"a\", \"\"}}, 1, 2))", "[0,null]", func() any {
		return both(portion([]row{{1, "a", ""}}, 1, 2))
	})
	bbCheck("func(t []row) []any { return []any{both(portion(t, 0, 5)), t[0].full} }([]row{{3, \"old\", \"Asha\"}})", "[[0,3],\"Asha\"]", func() any {
		return func(t []row) []any { return []any{both(portion(t, 0, 5)), t[0].full} }([]row{{3, "old", "Asha"}})
	})
}
