// 8.2 News feed and notifications
// Assignment: A page out of sorted lists. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-page.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

// top stands for "begin at the top", where the Python version has None.
const top = 1 << 62

// both puts the two results of page into one list, so that the tests can print them.
func both(posts []int, bookmark *int) []any { return []any{posts, bookmark} }

// page returns a pointer as the bookmark, because nil can then say that nothing older is left.
func page(lists [][]int, size, before int) ([]int, *int) {
	all := []int{}
	for _, list := range lists {
		all = append(all, list...)
	}
	slices.Sort(all)
	slices.Reverse(all)
	out := []int{}
	for _, n := range slices.Compact(all) { // Compact keeps one of several equal neighbours
		if n >= before {
			continue
		}
		if len(out) == size {
			return out, &out[size-1]
		}
		out = append(out, n)
	}
	return out, nil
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
	bbCheck("both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, top))", "[[99,98,95,91],91]", func() any {
		return both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, top))
	})
	bbCheck("both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, 91))", "[[90,80,70],null]", func() any {
		return both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, 91))
	})
	bbCheck("both(page([][]int{{5, 4, 3}, {5, 4}}, 2, top))", "[[5,4],4]", func() any {
		return both(page([][]int{{5, 4, 3}, {5, 4}}, 2, top))
	})
	bbCheck("both(page([][]int{{5, 4}, {5, 4}}, 2, top))", "[[5,4],null]", func() any {
		return both(page([][]int{{5, 4}, {5, 4}}, 2, top))
	})
	bbCheck("both(page(nil, 3, top))", "[[],null]", func() any {
		return both(page(nil, 3, top))
	})
}
