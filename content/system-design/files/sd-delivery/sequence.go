// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "sequence" in Go, from the Brainy Bytes System Design subject.
// Run it with go run sequence.go.

package main

import (
	"fmt"
	"strings"
)

// partition is the leader of one partition. For each producer it remembers the number that must come next.
type partition struct {
	log  []string
	next map[string]int
}

func (p *partition) append(producer string, number int, value string) string {
	next := p.next[producer]
	if number < next {
		return "known, not written again"
	}
	if number > next {
		return fmt.Sprintf("refused, number %d is missing", next)
	}
	p.log = append(p.log, value)
	p.next[producer] = number + 1
	return fmt.Sprintf("written at %d", len(p.log)-1)
}

func main() {
	p := &partition{next: map[string]int{}}
	fmt.Println("m0:         ", p.append("P7", 0, "m0"))
	fmt.Println("m1:         ", p.append("P7", 1, "m1"), "(the answer gets lost)")
	fmt.Println("m1 again:   ", p.append("P7", 1, "m1"))
	fmt.Println("m3 too soon:", p.append("P7", 3, "m3"))
	fmt.Println("m2:         ", p.append("P7", 2, "m2"))
	fmt.Println("m3 again:   ", p.append("P7", 3, "m3"))
	fmt.Printf("[%s]\n", strings.Join(p.log, ", "))

	// The program is started again. It gets a new producer id and sends m3 once more.
	fmt.Println("after a restart:", p.append("P8", 0, "m3"))
	fmt.Printf("[%s]\n", strings.Join(p.log, ", "))
}
