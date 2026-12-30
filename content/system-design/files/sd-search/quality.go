// 2.7 Search and typeahead
// Program "quality" in Go, from the Brainy Bytes System Design subject.
// Run it with go run quality.go.

// Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
package main

import (
	"fmt"
	"math"
	"sort"
	"strings"
)

var judged = map[string]int{"A": 2, "B": 1, "C": 0, "D": 0, "E": 2, "F": 0}

func good(grades []int) float64 {
	count := 0
	for _, g := range grades {
		if g > 0 {
			count++
		}
	}
	return float64(count)
}

func grades(hits []string) []int {
	var all []int
	for _, page := range hits {
		all = append(all, judged[page])
	}
	return all
}

// best returns all grades that people gave, the highest first.
func best() []int {
	var all []int
	for _, g := range judged {
		all = append(all, g)
	}
	sort.Sort(sort.Reverse(sort.IntSlice(all)))
	return all
}

func precision(hits []string, k int) float64 {
	return good(grades(hits[:k])) / float64(k)
}

func recall(hits []string, k int) float64 {
	return good(grades(hits[:k])) / good(best())
}

func dcg(grades []int) float64 {
	sum := 0.0
	for i, g := range grades {
		sum += float64(g) / math.Log2(float64(i+2)) // i starts at 0, and lower places count less
	}
	return sum
}

func ndcg(hits []string, k int) float64 {
	return dcg(grades(hits[:k])) / dcg(best()[:k]) // 1 is a perfect order
}

func main() {
	versions := []struct{ name, hits string }{{"old", "C A D B F"}, {"new", "A E C B D"}}
	for _, v := range versions {
		hits := strings.Fields(v.hits)
		fmt.Printf("%s [%s] precision %.2f  recall %.2f  nDCG %.3f\n",
			v.name, strings.Join(hits, ", "), precision(hits, 5), recall(hits, 5), ndcg(hits, 5))
	}
}
