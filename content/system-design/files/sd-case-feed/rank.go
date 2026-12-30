// 8.2 News feed and notifications
// Program "rank" in Go, from the Brainy Bytes System Design subject.
// Run it with go run rank.go.

// From candidates to a page: a score for each post, and never two posts of one author in a row.
package main

import (
	"cmp"
	"fmt"
	"math"
	"slices"
	"strconv"
	"strings"
)

type post struct {
	author    string
	hours     int
	closeness float64 // from 0 to 1
	likes     int
}

func (p post) score() float64 {
	digits := len(strconv.Itoa(p.likes))
	interest := p.closeness + 0.1*float64(digits)       // digits: 10 times the likes count only a little more
	return interest / math.Pow(float64(p.hours+2), 0.8) // an old post sinks
}

func authors(posts []post) string {
	var names []string
	for _, p := range posts {
		names = append(names, p.author)
	}
	return strings.Join(names, " ")
}

// thousands writes 9000 as 9,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	ranked := []post{
		{"asha", 1, 0.9, 12}, {"asha", 2, 0.9, 40}, {"asha", 3, 0.9, 5},
		{"star", 1, 0.2, 9000}, {"star", 6, 0.2, 20000},
		{"carl", 20, 0.8, 3}, {"dev", 4, 0.5, 30},
	}
	slices.SortStableFunc(ranked, func(a, b post) int { return cmp.Compare(b.score(), a.score()) })
	for _, p := range ranked {
		fmt.Printf("%.3f  %-4s %2d h old, %s likes\n", p.score(), p.author, p.hours, thousands(p.likes))
	}

	var page []post
	rest := slices.Clone(ranked)
	last := ""
	for len(rest) > 0 {
		at := slices.IndexFunc(rest, func(p post) bool { return p.author != last })
		at = max(at, 0) // if only one author is left, take the best one
		last = rest[at].author
		page = append(page, rest[at])
		rest = slices.Delete(rest, at, at+1)
	}
	fmt.Println("by score:    ", authors(ranked))
	fmt.Println("on the page: ", authors(page))
}
