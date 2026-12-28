// 7.8 Security and privacy architecture
// Program "dates" in Go, from the Brainy Bytes System Design subject.
// Run it with go run dates.go.

// Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
package main

import (
	"cmp"
	"fmt"
	"strings"
	"time"
)

const day = 24 * time.Hour

func date(year int, month time.Month, d int) time.Time {
	return time.Date(year, month, d, 0, 0, 0, 0, time.UTC)
}

func main() {
	phases := []struct {
		start time.Time
		text  string
	}{
		{date(2026, time.November, 13), "consent managers can register"},
		{date(2027, time.May, 13), "duties of companies and rights of people"},
	}
	for _, today := range []time.Time{date(2026, time.October, 1), date(2026, time.December, 25), date(2027, time.June, 1)} {
		var active []string
		waiting := 0
		for _, p := range phases {
			if !p.start.After(today) {
				active = append(active, p.text)
			} else if waiting == 0 {
				waiting = int(p.start.Sub(today) / day)
			}
		}
		inForce := cmp.Or(strings.Join(active, "; "), "only the first part")
		fmt.Println(today.Format(time.DateOnly), "| in force:", inForce, "| next part in", waiting, "days")
	}

	known := time.Date(2027, time.June, 4, 18, 30, 0, 0, time.UTC) // a Friday evening
	due := known.Add(72 * time.Hour)
	fmt.Println("leak known:", known.Format("Monday 15:04"), "| detailed report due:", due.Format("Monday 15:04"))
	asked := date(2027, time.June, 4)
	fmt.Println("a request of a person, answered within 90 days: until", asked.AddDate(0, 0, 90).Format(time.DateOnly))
}
