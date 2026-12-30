//== starter
// One hit is [2]float64{position, score}, so that the result is a list of pairs.
func search(pages []string, question string, k1, b float64) [][2]float64 {
	// your code here. Begin with hits := [][2]float64{}, and math.Round(score*1000)/1000 leaves 3 digits
	return [][2]float64{{-1, 0}}
}
//== solution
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
//== tests
search([]string{"red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"}, "red teapot", 1.2, 0.75)
search([]string{"a b", "a b"}, "b b", 1.2, 0.75)
search([]string{"a a a", "a b c"}, "a", 0, 0.75)
search([]string{"x y"}, "z", 1.2, 0.75)
search([]string{}, "red", 1.2, 0.75)
