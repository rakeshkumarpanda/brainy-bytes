// 1.5 The design interview method
// Program "order" in Go, from the Brainy Bytes System Design subject.
// Run it with go run order.go.

// Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
package main

import "fmt"

type scan struct{ eventID, scannedAt, text string }

func main() {
	arrivals := []scan{
		{"e1", "08:00", "accepted in Pune"},
		{"e2", "14:10", "left Pune"},
		{"e4", "19:45", "out for delivery"},
		{"e4", "19:45", "out for delivery"}, // the scanner got no answer and sent it again
		{"e5", "20:30", "delivered"},
		{"e3", "18:20", "arrived in Mumbai"}, // this scanner had no network for two hours
	}

	// The simple way: count every message and let the newest message win.
	count, status := 0, ""
	for _, s := range arrivals {
		count++
		status = s.text
	}
	fmt.Println("by arrival:  ", count, "scans, status:", status)

	// The careful way: one row per event id, and the time of the scan decides.
	rows := map[string]scan{}
	var latest scan
	for _, s := range arrivals {
		if _, known := rows[s.eventID]; known {
			continue
		}
		rows[s.eventID] = s
		if s.scannedAt > latest.scannedAt {
			latest = s
		}
	}
	fmt.Println("by scan time:", len(rows), "scans, status:", latest.text)
}
