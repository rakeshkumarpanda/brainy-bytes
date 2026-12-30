// 1.3 Latency numbers, percentiles and estimation
// Program "latency" in Go, from the Brainy Bytes System Design subject.
// Run it with go run latency.go.

// Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
package main

import "fmt"

type entry struct {
	name  string
	value float64
}

func human(seconds float64) string {
	for _, unit := range []entry{{"years", 31_536_000}, {"days", 86_400}, {"hours", 3_600}, {"minutes", 60}} {
		if seconds >= unit.value {
			return fmt.Sprintf("%.1f %s", seconds/unit.value, unit.name)
		}
	}
	return fmt.Sprintf("%.1f seconds", seconds)
}

// thousands writes 20000 as 20,000.
func thousands(n float64) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	whole := int(n)
	return fmt.Sprintf("%s,%03d", thousands(float64(whole/1000)), whole%1000)
}

func main() {
	table := []entry{
		{"L1 cache read", 0.5}, {"main memory read", 100}, {"send 2 KB over 1 Gbps", 20_000},
		{"read 1 MB from memory", 250_000}, {"disk seek", 8_000_000},
		{"read 1 MB from disk", 20_000_000}, {"US to Europe and back", 150_000_000},
	}
	for _, row := range table {
		fmt.Printf("%-24s %13s ns   like %s\n", row.name, thousands(row.value), human(row.value))
	}
}
