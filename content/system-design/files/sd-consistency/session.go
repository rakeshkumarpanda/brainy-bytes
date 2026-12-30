// 4.3 Consistency: what readers may expect
// Program "session" in Go, from the Brainy Bytes System Design subject.
// Run it with go run session.go.

// Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
package main

import (
	"fmt"
	"strings"
)

type replica struct {
	name string
	lag  int
	log  []int // the times of all writes
}

func (r *replica) version(now int) int {
	n := 0
	for _, written := range r.log {
		if written+r.lag <= now {
			n++
		}
	}
	return n
}

func run(withToken bool) string {
	fast, slow := &replica{name: "fast", lag: 10}, &replica{name: "slow", lag: 80}
	token := 0
	var out []string
	steps := []struct {
		start int
		from  *replica // nil means: this step is a write
	}{{0, nil}, {20, fast}, {30, slow}, {50, nil}, {70, slow}, {150, slow}}
	for _, step := range steps {
		if step.from == nil {
			fast.log = append(fast.log, step.start)
			slow.log = append(slow.log, step.start)
			token = max(token, len(fast.log)) // the number of this write
			out = append(out, fmt.Sprintf("%d: write %d", step.start, len(fast.log)))
			continue
		}
		now := step.start
		for withToken && step.from.version(now) < token {
			now++ // this copy is too old for me, wait
		}
		v := step.from.version(now)
		token = max(token, v)
		told := fmt.Sprintf("%d: %s says %d", step.start, step.from.name, v)
		if now > step.start {
			told += fmt.Sprintf(" after %d", now-step.start)
		}
		out = append(out, told)
	}
	return strings.Join(out, "   ")
}

func main() {
	fmt.Println("without:", run(false))
	fmt.Println("token:  ", run(true))
}
