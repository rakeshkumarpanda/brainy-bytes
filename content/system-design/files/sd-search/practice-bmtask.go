// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-bmtask.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// One hit is [2]float64{position, score}, so that the result is a list of pairs.
func search(pages []string, question string, k1, b float64) [][2]float64 {
	// your code here. Begin with hits := [][2]float64{}, and math.Round(score*1000)/1000 leaves 3 digits
	return [][2]float64{{-1, 0}}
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
	bbCheck("search([]string{\"red teapot\", \"teapot with red lid and cup\", \"red red red scarf\", \"green tea for two\"}, \"red teapot\", 1.2, 0.75)", "[[0,1.32],[1,0.872],[2,0.56]]", func() any {
		return search([]string{"red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"}, "red teapot", 1.2, 0.75)
	})
	bbCheck("search([]string{\"a b\", \"a b\"}, \"b b\", 1.2, 0.75)", "[[0,0.182],[1,0.182]]", func() any {
		return search([]string{"a b", "a b"}, "b b", 1.2, 0.75)
	})
	bbCheck("search([]string{\"a a a\", \"a b c\"}, \"a\", 0, 0.75)", "[[0,0.182],[1,0.182]]", func() any {
		return search([]string{"a a a", "a b c"}, "a", 0, 0.75)
	})
	bbCheck("search([]string{\"x y\"}, \"z\", 1.2, 0.75)", "[]", func() any {
		return search([]string{"x y"}, "z", 1.2, 0.75)
	})
	bbCheck("search([]string{}, \"red\", 1.2, 0.75)", "[]", func() any {
		return search([]string{}, "red", 1.2, 0.75)
	})
}
