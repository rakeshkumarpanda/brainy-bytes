// 2.7 Search and typeahead
// Program "bm25" in Go, from the Brainy Bytes System Design subject.
// Run it with go run bm25.go.

// BM25 by hand: four tiny pages and the question "red teapot".
package main

import (
	"fmt"
	"math"
	"strings"
)

type page struct {
	name  string
	words []string
}

func count(word string, words []string) int {
	found := 0
	for _, w := range words {
		if w == word {
			found++
		}
	}
	return found
}

func main() {
	pages := []page{
		{"A", strings.Fields("red teapot")}, {"B", strings.Fields("teapot with red lid and cup")},
		{"C", strings.Fields("red red red scarf")}, {"D", strings.Fields("green tea for two")},
	}
	question := []string{"red", "teapot"}
	k1, b := 1.2, 0.75

	total, length := len(pages), 0
	for _, p := range pages {
		length += len(p.words)
	}
	average := float64(length) / float64(total)

	idf := map[string]float64{}
	for _, word := range question {
		n := 0 // pages that contain the word
		for _, p := range pages {
			if count(word, p.words) > 0 {
				n++
			}
		}
		idf[word] = math.Log(1 + (float64(total-n)+0.5)/(float64(n)+0.5))
		fmt.Printf("%-7s in %d of %d pages, weight %.4f\n", word, n, total, idf[word])
	}

	for _, p := range pages {
		size := 1 - b + b*float64(len(p.words))/average // 1 for a page of average length
		score := 0.0
		var parts []string
		for _, word := range question {
			f := float64(count(word, p.words))
			part := idf[word] * f * (k1 + 1) / (f + k1*size)
			parts = append(parts, fmt.Sprint(math.Round(part*1000)/1000))
			score += part
		}
		fmt.Printf("%s: length %d, size factor %.3f, parts [%s], score %.3f\n", p.name, len(p.words), size, strings.Join(parts, ", "), score)
	}
}
