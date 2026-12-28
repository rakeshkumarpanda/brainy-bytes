// 4.3 Consistency: what readers may expect
// Program "causal" in Go, from the Brainy Bytes System Design subject.
// Run it with go run causal.go.

// A copy that shows a message only when everything that its writer had seen is there too.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type message struct {
	name  string
	needs []string
}

type replica struct {
	careful bool
	shown   []string
	waiting []message
}

// ready says whether everything that the message needs has been shown already.
func (r *replica) ready(m message) bool {
	if !r.careful {
		return true
	}
	for _, n := range m.needs {
		if !slices.Contains(r.shown, n) {
			return false
		}
	}
	return true
}

func (r *replica) receive(m message) {
	r.waiting = append(r.waiting, m)
	for { // one arrival may set free several others
		i := slices.IndexFunc(r.waiting, r.ready)
		if i < 0 {
			return
		}
		r.shown = append(r.shown, r.waiting[i].name)
		r.waiting = slices.Delete(r.waiting, i, i+1)
	}
}

func main() {
	lost := message{"A: I lost my ring", nil}
	found := message{"A: I found it", []string{"A: I lost my ring"}}
	nice := message{"B: how wonderful", []string{"A: I lost my ring", "A: I found it"}}
	cat := message{"C: my cat sleeps", nil}

	arrivals := []message{lost, nice, cat, found} // the order in which the messages reach Tokyo
	for _, careful := range []bool{false, true} {
		tokyo := &replica{careful: careful}
		if careful {
			fmt.Println("causal copy:")
		} else {
			fmt.Println("simple copy:")
		}
		for _, m := range arrivals {
			tokyo.receive(m)
			var seen []string
			for _, s := range tokyo.shown {
				seen = append(seen, s[3:])
			}
			fmt.Printf("   %-15s arrives, readers see: %s\n", m.name[3:], strings.Join(seen, " | "))
		}
	}
}
