// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Walk through pages that have ties. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-walk.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"cmp"
	"slices"
)

type row [2]int // the second and the id

func newestFirst(a, b row) int {
	return cmp.Or(cmp.Compare(b[0], a[0]), cmp.Compare(b[1], a[1])) // the id decides if the seconds are equal
}

// page returns the rows of this page and the cursor for the next one as a pair. The cursor is nil if nothing follows.
func page(rows []row, size int, cursor *row) [2]any {
	behind := []row{}
	for _, r := range rows {
		if cursor == nil || newestFirst(*cursor, r) < 0 {
			behind = append(behind, r)
		}
	}
	slices.SortFunc(behind, newestFirst)
	if len(behind) <= size {
		return [2]any{behind, nil}
	}
	some := behind[:size]
	return [2]any{some, some[size-1]}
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
	bbCheck("page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, nil)", "[[[5,7],[5,6]],[5,6]]", func() any {
		return page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, nil)
	})
	bbCheck("page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, &row{5, 6})", "[[[5,5],[4,4]],null]", func() any {
		return page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, &row{5, 6})
	})
	bbCheck("page([]row{{4, 4}, {5, 5}, {9, 8}, {5, 6}, {5, 7}}, 2, &row{5, 6})", "[[[5,5],[4,4]],null]", func() any {
		return page([]row{{4, 4}, {5, 5}, {9, 8}, {5, 6}, {5, 7}}, 2, &row{5, 6})
	})
	bbCheck("page([]row{{1, 1}, {2, 2}, {3, 3}}, 2, nil)", "[[[3,3],[2,2]],[2,2]]", func() any {
		return page([]row{{1, 1}, {2, 2}, {3, 3}}, 2, nil)
	})
	bbCheck("page([]row{{1, 1}}, 3, &row{1, 1})", "[[],null]", func() any {
		return page([]row{{1, 1}}, 3, &row{1, 1})
	})
	bbCheck("page([]row{}, 3, nil)", "[[],null]", func() any {
		return page([]row{}, 3, nil)
	})
}
