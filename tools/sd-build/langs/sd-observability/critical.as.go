//== starter
import (
	"fmt"
	"strings"
)

// The first span has no parent, so its parent is an empty text.
type span struct {
	id, parent string
	start, end int
}

func selfTimes(spans []span) map[string]int {
	// your code here
	return map[string]int{}
}

// check writes the times as text for the tests, in the order of the spans.
func check(spans []span) string {
	own := selfTimes(spans)
	parts := []string{}
	for _, s := range spans {
		parts = append(parts, fmt.Sprintf("%s: %d", s.id, own[s.id]))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}
//== solution
import (
	"fmt"
	"strings"
)

// The first span has no parent, so its parent is an empty text.
type span struct {
	id, parent string
	start, end int
}

func selfTimes(spans []span) map[string]int {
	own := map[string]int{}
	for _, s := range spans {
		own[s.id] = s.end - s.start
	}
	for _, s := range spans {
		if s.parent != "" {
			own[s.parent] -= s.end - s.start
		}
	}
	return own
}

// check writes the times as text for the tests, in the order of the spans.
func check(spans []span) string {
	own := selfTimes(spans)
	parts := []string{}
	for _, s := range spans {
		parts = append(parts, fmt.Sprintf("%s: %d", s.id, own[s.id]))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}
//== tests
check([]span{{"a", "", 0, 100}})
check([]span{{"a", "", 0, 100}, {"b", "a", 20, 80}})
check([]span{{"g", "", 0, 260}, {"o", "g", 20, 250}, {"s", "o", 50, 90}, {"p", "o", 90, 250}})
check([]span{})
