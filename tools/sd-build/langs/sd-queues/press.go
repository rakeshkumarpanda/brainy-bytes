//@note The queue is a slice. Taking from the front moves its start with queue[1:]. Between goroutines the usual queue is a channel with a buffer, and the size of the buffer is the limit.
// Too much work, for ever. A queue without a limit against a queue with one.
package main

import "fmt"

const seconds, arrive, capacity, patience = 60, 12, 10, 5

type result struct{ good, late, refused, waiting int }

func run(limit int) result {
	var r result
	var queue []int
	for now := range seconds {
		for range arrive {
			if limit > 0 && len(queue) >= limit {
				r.refused++ // an honest and immediate no
			} else {
				queue = append(queue, now) // remember when it came
			}
		}
		for i := 0; i < capacity && len(queue) > 0; i++ {
			came := queue[0]
			queue = queue[1:]
			if now-came <= patience {
				r.good++
			} else {
				r.late++ // work for somebody who has left
			}
		}
	}
	r.waiting = len(queue)
	return r
}

func main() {
	fmt.Println("limit    in time   too late   refused   still waiting")
	for _, limit := range []int{0, 200, 50, 10} {
		name := fmt.Sprint(limit)
		if limit == 0 {
			name = "none"
		}
		r := run(limit)
		fmt.Printf("%5s  %8d %10d %9d %15d\n", name, r.good, r.late, r.refused, r.waiting)
	}
}
