// 2.7 Search and typeahead
// Program "invert" in Go, from the Brainy Bytes System Design subject.
// Run it with go run invert.go.

// Build an inverted index from five tiny pages, then answer a question with two words.
package main

import (
	"fmt"
	"sort"
	"strings"
)

var stop = map[string]bool{"the": true, "and": true, "a": true, "with": true}

func words(text string) []string {
	notLetter := func(r rune) bool { return r < 'a' || r > 'z' }
	var found []string
	for _, word := range strings.FieldsFunc(strings.ToLower(text), notLetter) { // small letters, no commas
		if !stop[word] {
			found = append(found, strings.TrimSuffix(word, "s"))
		}
	}
	return found
}

func both(a, b []int) ([]int, int) {
	i, j, steps := 0, 0, 0
	var found []int
	for i < len(a) && j < len(b) {
		steps++
		switch {
		case a[i] == b[j]:
			found = append(found, a[i])
			i++
			j++
		case a[i] < b[j]:
			i++ // the smaller number cannot be in the other list
		default:
			j++
		}
	}
	return found, steps
}

// show writes a list with commas.
func show(numbers []int) string {
	return strings.ReplaceAll(fmt.Sprint(numbers), " ", ", ")
}

func main() {
	pages := []string{"The red teapot", "Teapots and cups", "A red scarf, very red",
		"Cup with a red lid", "Two small red teapots"}
	index := map[string][]int{}
	for i, text := range pages {
		number := i + 1
		for _, word := range words(text) {
			list := index[word]
			if len(list) == 0 || list[len(list)-1] != number { // a word can stand twice on a page
				index[word] = append(list, number) // pages come in order, so every list is sorted
			}
		}
	}
	var all []string
	for word := range index {
		all = append(all, word)
	}
	sort.Strings(all)
	for _, word := range all {
		fmt.Printf("%-7s %s\n", word, show(index[word]))
	}

	question := words("Red Teapots")
	first, second := question[0], question[1]
	found, steps := both(index[first], index[second])
	fmt.Println("question:", first, "+", second, "-> pages, steps:", show(found), steps)
}
