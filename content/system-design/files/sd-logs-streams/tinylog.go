// 5.1 Logs, Kafka and brokers
// Program "tinylog" in Go, from the Brainy Bytes System Design subject.
// Run it with go run tinylog.go.

// A model of a log broker in plain Go. It is not Kafka, but the rules are the same.
package main

import (
	"fmt"
	"strings"
)

type eventLog struct {
	events []string
	first  int            // the offset of the oldest event that is still kept
	places map[string]int // reader -> next offset
}

func (l *eventLog) write(event string) int {
	l.events = append(l.events, event)
	return l.first + len(l.events) - 1
}

func (l *eventLog) read(reader string) string {
	const most = 3
	place := max(l.places[reader], l.first)
	batch := l.events[place-l.first:]
	batch = batch[:min(most, len(batch))]
	l.places[reader] = place + len(batch)
	return fmt.Sprintf("(%d, [%s])", place, strings.Join(batch, ", "))
}

func (l *eventLog) keepOnly(count int) {
	gone := max(0, len(l.events)-count)
	l.events = l.events[gone:]
	l.first += gone
}

func main() {
	log := &eventLog{places: map[string]int{}}
	for n := 1; n < 8; n++ {
		log.write(fmt.Sprintf("order %d", n))
	}
	fmt.Println("invoices  ", log.read("invoices"))
	fmt.Println("invoices  ", log.read("invoices"))
	fmt.Println("statistics", log.read("statistics"))
	log.keepOnly(4)
	fmt.Println("after the clean-up the log starts at offset", log.first)
	fmt.Println("invoices  ", log.read("invoices"))
	fmt.Println("newcomer  ", log.read("newcomer"))
	fmt.Println("written at", log.write("order 8"))
}
