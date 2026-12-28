//@note The package container/heap needs five small methods that say how the entries are kept and compared. After that heap.Pop gives the smallest one, as heappop does in Python.
// Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
package main

import (
	"container/heap"
	"fmt"
	"strings"
)

const fetch, gap = 1, 10

type site struct {
	name  string
	pages int
}

type turn struct {
	ready int
	site  string
}

type turns []turn

func (t turns) Len() int      { return len(t) }
func (t turns) Swap(i, j int) { t[i], t[j] = t[j], t[i] }
func (t *turns) Push(x any)   { *t = append(*t, x.(turn)) }

// Less compares the times first, and the names if the times are equal.
func (t turns) Less(i, j int) bool {
	if t[i].ready != t[j].ready {
		return t[i].ready < t[j].ready
	}
	return t[i].site < t[j].site
}

func (t *turns) Pop() any {
	last := len(*t) - 1
	x := (*t)[last]
	*t = (*t)[:last]
	return x
}

func main() {
	sites := []site{{"big", 6}, {"news", 3}, {"blog", 2}, {"shop", 1}}

	// One line for all: take the next address, and wait if its site needs a rest.
	now, rested := 0, map[string]int{}
	for _, s := range sites {
		for range s.pages {
			now = max(now, rested[s.name])
			rested[s.name] = now + gap
			now += fetch
		}
	}
	fmt.Println("one line for all:     ", now, "seconds")

	// One line for each site, and a heap that knows which site may be asked first.
	left, waiting := map[string]int{}, &turns{}
	for _, s := range sites {
		left[s.name] = s.pages
		heap.Push(waiting, turn{0, s.name})
	}
	now = 0
	var order []string
	for waiting.Len() > 0 {
		t := heap.Pop(waiting).(turn)
		now = max(now, t.ready)
		order = append(order, t.site)
		left[t.site]--
		if left[t.site] > 0 {
			heap.Push(waiting, turn{now + gap, t.site})
		}
		now += fetch
	}
	fmt.Println("one line for each site:", now, "seconds")
	fmt.Println("order:", strings.Join(order, " "))
}
