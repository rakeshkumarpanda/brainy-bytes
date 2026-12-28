// 2.7 Search and typeahead
// Program "trie" in Go, from the Brainy Bytes System Design subject.
// Run it with go run trie.go.

// A trie for suggestions. Every node keeps the best three completions below it.
package main

import (
	"fmt"
	"sort"
	"strings"
)

type entry struct {
	word  string
	count int
}

type node struct {
	next map[rune]*node
	best []entry
}

type trie struct {
	root  *node
	nodes int
}

func (t *trie) add(word string, count int) {
	at := t.root
	for _, letter := range word {
		if at.next[letter] == nil {
			at.next[letter] = &node{next: map[rune]*node{}}
			t.nodes++
		}
		at = at.next[letter]
		best := append(at.best, entry{word, count})
		sort.Slice(best, func(i, j int) bool { // most wanted first, then by name
			if best[i].count != best[j].count {
				return best[i].count > best[j].count
			}
			return best[i].word < best[j].word
		})
		at.best = best[:min(3, len(best))]
	}
}

func (t *trie) suggest(prefix string) []string {
	at := t.root
	for _, letter := range prefix {
		at = at.next[letter]
		if at == nil {
			return nil
		}
	}
	var words []string
	for _, e := range at.best {
		words = append(words, e.word)
	}
	return words
}

func main() {
	words := []entry{{"tea", 90}, {"teapot", 60}, {"teacher", 80}, {"team", 95}, {"ten", 40}, {"toy", 70}}
	t := &trie{root: &node{next: map[rune]*node{}}, nodes: 1}
	letters := 0
	for _, e := range words {
		t.add(e.word, e.count)
		letters += len(e.word)
	}
	fmt.Println("letters in all words:", letters, " nodes:", t.nodes)
	for _, prefix := range []string{"t", "te", "tea", "teap", "x"} {
		fmt.Printf("%-5s [%s]\n", prefix, strings.Join(t.suggest(prefix), ", "))
	}
}
