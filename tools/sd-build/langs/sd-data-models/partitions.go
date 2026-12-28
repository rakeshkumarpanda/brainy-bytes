// @note The text speaks of the function insort of Python. Here slices.BinarySearchFunc finds the place of a row and slices.Insert puts it there. A map of Go has no order, so the program sorts the partitions before it prints them.
// A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strings"
)

// key is the partition key.
type key struct {
	channel string
	day     int
}

type row struct {
	hour int // the clustering key
	text string
}

const machines = 3

var store [machines]map[key][]row // machine -> partition key -> sorted rows

// machineOf is a simple hash, so that every run gives the same result.
func machineOf(k key) int {
	h := 7
	for _, letter := range fmt.Sprintf("('%s', %d)", k.channel, k.day) {
		h = (h*31 + int(letter)) % 9973
	}
	return h % machines
}

func insert(channel string, day, hour int, text string) {
	k := key{channel, day}
	partitions := store[machineOf(k)]
	at, _ := slices.BinarySearchFunc(partitions[k], hour, func(r row, hour int) int { return cmp.Compare(r.hour, hour) })
	partitions[k] = slices.Insert(partitions[k], at, row{hour, text})
}

func newest(channel string, day, n int) []row {
	k := key{channel, day}
	rows := slices.Clone(store[machineOf(k)][k])
	slices.Reverse(rows)
	return rows[:min(n, len(rows))] // one machine, one partition, the last rows
}

func main() {
	for i := range store {
		store[i] = map[key][]row{}
	}
	insert("family", 1, 9, "good morning")
	insert("work", 1, 10, "meeting at noon")
	insert("family", 1, 12, "lunch is ready")
	insert("family", 1, 11, "a late message")
	insert("family", 2, 8, "new day")

	var texts []string
	for _, r := range newest("family", 1, 2) {
		texts = append(texts, fmt.Sprintf("(%d, '%s')", r.hour, r.text))
	}
	fmt.Printf("newest two of family on day 1: [%s]\n", strings.Join(texts, ", "))

	looked := 0
	for i, partitions := range store {
		var keys []key
		for k := range partitions {
			keys = append(keys, k)
		}
		slices.SortFunc(keys, func(a, b key) int { return cmp.Compare(a.day, b.day) })
		var parts []string
		for _, k := range keys {
			parts = append(parts, fmt.Sprintf("('%s', %d): %d", k.channel, k.day, len(partitions[k])))
			looked += len(partitions[k])
		}
		fmt.Printf("machine %d holds {%s}\n", i+1, strings.Join(parts, ", "))
	}

	wanted := "lunch is ready"
	fmt.Printf("who wrote '%s'? no key given, so all %d rows on all %d machines must be read\n", wanted, looked, machines)
}
