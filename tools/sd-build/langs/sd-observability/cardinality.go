//@note The memory is what the runtime of Go reports as used heap after a garbage collection.
//@varies One series costs about 600 bytes here in place of 900, because the names and labels are stored in a shorter form. So the description is about a quarter of the whole and not half of it. The number of series is the same, and the label for the user multiplies the memory by a hundred here too.
// What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
package main

import (
	"fmt"
	"math"
	"runtime"
	"strings"
)

type label struct{ name, value string }

type labelSet struct {
	name   string
	values []string
}

func numbered(form string, n int) []string {
	values := make([]string, n)
	for i := range values {
		values[i] = fmt.Sprintf(form, i)
	}
	return values
}

// product gives every combination of the values, one after another.
func product(sets []labelSet, chosen []label, visit func([]label)) {
	if len(sets) == 0 {
		visit(chosen)
		return
	}
	for _, value := range sets[0].values {
		product(sets[1:], append(chosen, label{sets[0].name, value}), visit)
	}
}

func key(labels []label) string {
	parts := make([]string, len(labels))
	for i, l := range labels {
		parts[i] = l.name + `="` + l.value + `"`
	}
	return strings.Join(parts, ",")
}

func memory() uint64 {
	runtime.GC()
	var stats runtime.MemStats
	runtime.ReadMemStats(&stats)
	return stats.HeapAlloc
}

// store creates every series that these labels can produce and measures the memory.
func store(sets []labelSet) (n int, used float64) {
	before := memory()
	series := map[string][]float64{}
	//@ Every combination of the values, one after another.
	product(sets, nil, func(labels []label) {
		//@ The values of the last hour, 8 bytes each.
		series[key(labels)] = make([]float64, 60) // the last hour, one value per minute
	})
	used = float64(memory() - before)
	return len(series), used
}

// comma puts a comma between the thousands.
func comma(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", comma(n/1000), n%1000)
}

func main() {
	all := []labelSet{
		{"route", numbered("/api/v1/endpoint-%d", 20)},
		{"status", []string{"200", "400", "404", "500", "503"}},
		{"pod", numbered("orders-7c9f-%03d", 10)},
		//@ Only 100 users, so that the test fits into your computer.
		{"user", numbered("user-%06d", 100)}, // only 100 of them, for this small test
	}
	each := 0.0
	for i, set := range all {
		n, used := store(all[:i+1])
		each = used / float64(n)
		kilobytes := int(math.Round(used/10_000)) * 10
		fmt.Printf("+ %-7s %4d values   %8s series   about %8s KB\n", set.name, len(set.values), comma(n), comma(kilobytes))
	}

	fmt.Printf("one series costs about %.0f bytes here\n", math.Round(each/100)*100)
	//@ The sum for a real shop, without building it.
	real := 20 * 5 * 10 * 1_000_000
	fmt.Printf("with a million real users: %s series, about %.1f TB\n", comma(real), float64(real)*each/1e12)
}
