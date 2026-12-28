// 3.3 Logs, LSM trees and B-trees
// Assignment: Merge sorted files. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-mergefiles.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

type entry struct {
	key   int
	value string
	gone  bool // true for a tombstone, then value is empty
}

// show turns the entries into lists that the tests can print. A tombstone has nil as its value.
func show(entries []entry) [][]any {
	result := [][]any{}
	for _, e := range entries {
		if e.gone {
			result = append(result, []any{e.key, nil})
		} else {
			result = append(result, []any{e.key, e.value})
		}
	}
	return result
}

func mergeFiles(files [][]entry, last bool) []entry {
	newest := map[int]entry{}
	for i := len(files) - 1; i >= 0; i-- {
		for _, e := range files[i] {
			newest[e.key] = e
		}
	}
	var result []entry
	for _, e := range newest {
		if !last || !e.gone {
			result = append(result, e)
		}
	}
	sort.Slice(result, func(i, j int) bool { return result[i].key < result[j].key })
	return result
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
	bbCheck("show(mergeFiles([][]entry{{{1, \"new\", false}, {3, \"c\", false}}, {{1, \"old\", false}, {2, \"b\", false}}}, true))", "[[1,\"new\"],[2,\"b\"],[3,\"c\"]]", func() any {
		return show(mergeFiles([][]entry{{{1, "new", false}, {3, "c", false}}, {{1, "old", false}, {2, "b", false}}}, true))
	})
	bbCheck("show(mergeFiles([][]entry{{{2, \"\", true}}, {{1, \"a\", false}, {2, \"b\", false}}}, true))", "[[1,\"a\"]]", func() any {
		return show(mergeFiles([][]entry{{{2, "", true}}, {{1, "a", false}, {2, "b", false}}}, true))
	})
	bbCheck("show(mergeFiles([][]entry{{{2, \"\", true}}, {{1, \"a\", false}, {2, \"b\", false}}}, false))", "[[1,\"a\"],[2,null]]", func() any {
		return show(mergeFiles([][]entry{{{2, "", true}}, {{1, "a", false}, {2, "b", false}}}, false))
	})
	bbCheck("show(mergeFiles([][]entry{{{5, \"z\", false}}, {{5, \"\", true}}, {{5, \"y\", false}}}, true))", "[[5,\"z\"]]", func() any {
		return show(mergeFiles([][]entry{{{5, "z", false}}, {{5, "", true}}, {{5, "y", false}}}, true))
	})
	bbCheck("show(mergeFiles(nil, true))", "[]", func() any {
		return show(mergeFiles(nil, true))
	})
}
