// 7.5 Several regions and disaster recovery
// Program "objectives" in Go, from the Brainy Bytes System Design subject.
// Run it with go run objectives.go.

// The two numbers of a recovery, worked out from the clock on the wall.
package main

import (
	"fmt"
	"time"
)

func at(text string) time.Time {
	moment, err := time.Parse("15:04", text)
	if err != nil {
		panic(err)
	}
	return moment
}

func main() {
	lastBackup := at("02:00")
	disaster := at("13:20")
	noticed := at("13:35")
	decided := at("14:10")
	dataGB := 720.0
	mbPerS := 100.0
	checkingMin := 30.0

	lost := disaster.Sub(lastBackup).Minutes()
	copying := dataGB * 1000 / mbPerS / 60
	parts := []struct {
		name    string
		minutes float64
	}{
		{"until noticed", noticed.Sub(disaster).Minutes()},
		{"until decided", decided.Sub(noticed).Minutes()},
		{"copying", copying},
		{"checking", checkingMin},
	}
	closed := 0.0
	fmt.Printf("work lost: %.1f hours\n", lost/60)
	for _, part := range parts {
		fmt.Printf("  %-14s %5.0f min\n", part.name, part.minutes)
		closed += part.minutes
	}
	fmt.Printf("closed for: %.1f hours\n", closed/60)
	fmt.Println("promise of 1 hour lost work kept: ", lost <= 60)
	fmt.Println("promise of 4 hours closed kept:   ", closed <= 240)
}
