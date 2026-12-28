// 5.4 Batch and stream processing
// Assignment: A join with two fingers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-merge.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type row struct {
	key   int
	value string
}

// A match holds the key, the left value and the right value: match{1, "a", "x"}
type match []any

func mergeJoin(left, right []row) []match {
	result := []match{}
	i, j := 0, 0
	for i < len(left) && j < len(right) {
		key := left[i].key
		if key < right[j].key {
			i++
			continue
		}
		if key > right[j].key {
			j++
			continue
		}
		first := j // the group of the right side goes from first to j
		for j < len(right) && right[j].key == key {
			j++
		}
		for ; i < len(left) && left[i].key == key; i++ {
			for _, r := range right[first:j] {
				result = append(result, match{key, left[i].value, r.value})
			}
		}
	}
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
	bbCheck("mergeJoin([]row{{1, \"a\"}, {2, \"b\"}}, []row{{1, \"x\"}, {3, \"z\"}})", "[[1,\"a\",\"x\"]]", func() any {
		return mergeJoin([]row{{1, "a"}, {2, "b"}}, []row{{1, "x"}, {3, "z"}})
	})
	bbCheck("mergeJoin([]row{{1, \"a\"}, {1, \"b\"}}, []row{{1, \"x\"}, {1, \"y\"}})", "[[1,\"a\",\"x\"],[1,\"a\",\"y\"],[1,\"b\",\"x\"],[1,\"b\",\"y\"]]", func() any {
		return mergeJoin([]row{{1, "a"}, {1, "b"}}, []row{{1, "x"}, {1, "y"}})
	})
	bbCheck("mergeJoin([]row{{2, \"a\"}}, []row{{1, \"x\"}, {2, \"y\"}, {2, \"z\"}, {5, \"q\"}})", "[[2,\"a\",\"y\"],[2,\"a\",\"z\"]]", func() any {
		return mergeJoin([]row{{2, "a"}}, []row{{1, "x"}, {2, "y"}, {2, "z"}, {5, "q"}})
	})
	bbCheck("mergeJoin(nil, []row{{1, \"x\"}})", "[]", func() any {
		return mergeJoin(nil, []row{{1, "x"}})
	})
	bbCheck("mergeJoin([]row{{1, \"a\"}, {3, \"c\"}, {3, \"d\"}}, []row{{2, \"x\"}, {3, \"y\"}})", "[[3,\"c\",\"y\"],[3,\"d\",\"y\"]]", func() any {
		return mergeJoin([]row{{1, "a"}, {3, "c"}, {3, "d"}}, []row{{2, "x"}, {3, "y"}})
	})
}
