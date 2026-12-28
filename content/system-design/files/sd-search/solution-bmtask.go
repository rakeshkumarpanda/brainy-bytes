// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-bmtask.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"math"
	"sort"
	"strings"
)

func count(word string, text []string) int {
	found := 0
	for _, w := range text {
		if w == word {
			found++
		}
	}
	return found
}

// One hit is [2]float64{position, score}, so that the result is a list of pairs.
func search(pages []string, question string, k1, b float64) [][2]float64 {
	var texts [][]string
	length := 0
	for _, page := range pages {
		text := strings.Fields(page)
		texts = append(texts, text)
		length += len(text)
	}
	average := float64(length) / float64(len(pages))
	scores := make([]float64, len(pages))
	seen := map[string]bool{}
	for _, word := range strings.Fields(question) {
		if seen[word] {
			continue // a word that appears twice counts once
		}
		seen[word] = true
		n := 0
		for _, text := range texts {
			if count(word, text) > 0 {
				n++
			}
		}
		idf := math.Log(1 + (float64(len(pages)-n)+0.5)/(float64(n)+0.5))
		for i, text := range texts {
			f := float64(count(word, text))
			if f > 0 {
				scores[i] += idf * f * (k1 + 1) / (f + k1*(1-b+b*float64(len(text))/average))
			}
		}
	}
	hits := [][2]float64{}
	for i, score := range scores {
		if score > 0 {
			hits = append(hits, [2]float64{float64(i), math.Round(score*1000) / 1000})
		}
	}
	// the hits are in the order of their positions, and a stable sort keeps this order for equal scores
	sort.SliceStable(hits, func(x, y int) bool { return hits[x][1] > hits[y][1] })
	return hits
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
