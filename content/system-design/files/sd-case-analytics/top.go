// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "top" in Go, from the Brainy Bytes System Design subject.
// Run it with go run top.go.

// Three servers counted songs. Each one sends only its own best three. Who is number one of all?
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strings"
)

type entry struct {
	song  string
	plays int
}

// addUp adds the numbers of each song.
func addUp(lists ...[]entry) (total []entry) {
	for _, list := range lists {
		for _, e := range list {
			i := slices.IndexFunc(total, func(t entry) bool { return t.song == e.song })
			if i < 0 {
				total = append(total, e)
			} else {
				total[i].plays += e.plays
			}
		}
	}
	return total
}

func top3(counts []entry) []entry {
	sorted := slices.Clone(counts)
	slices.SortStableFunc(sorted, func(a, b entry) int { return cmp.Compare(b.plays, a.plays) })
	return sorted[:min(3, len(sorted))]
}

func show(name string, entries []entry) {
	var parts []string
	for _, e := range entries {
		parts = append(parts, fmt.Sprintf("(%s, %d)", e.song, e.plays))
	}
	fmt.Println(name, "["+strings.Join(parts, ", ")+"]")
}

func main() {
	servers := [][]entry{
		{{"ant", 90}, {"bee", 85}, {"cat", 80}, {"owl", 79}},
		{{"dog", 95}, {"elk", 88}, {"fox", 84}, {"owl", 78}},
		{{"gnu", 92}, {"hen", 86}, {"jay", 81}, {"owl", 77}},
	}
	var best [][]entry
	for _, server := range servers {
		best = append(best, top3(server))
	}
	show("each sends its best 3:", top3(addUp(best...)))
	show("each sends everything:", top3(addUp(servers...)))

	homes := make([][]entry, 3) // now each song belongs to one server, chosen by its name
	for _, server := range servers {
		for _, e := range server {
			sum := 0
			for _, letter := range e.song {
				sum += int(letter)
			}
			homes[sum%3] = append(homes[sum%3], e)
		}
	}
	best = nil
	for _, home := range homes {
		best = append(best, top3(addUp(home)))
	}
	show("divided by song first:", top3(addUp(best...)))
}
