//@note A Go map gives an empty text for a key that is not there. The second value of the look, named there, tells an empty row from a missing one, and this program needs the difference.
// Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
package main

import (
	"crypto/sha256"
	"fmt"
	"maps"
	"strings"
)

type table map[int]string

// total is one short sum for many rows. In a database this is one question.
func total(t table, low, high int) string {
	var rows []string
	for n := low; n < high; n++ {
		value, there := t[n]
		if !there {
			value = "None"
		}
		rows = append(rows, fmt.Sprintf("%d=%s", n, value))
	}
	sum := sha256.Sum256([]byte(strings.Join(rows, "|")))
	return fmt.Sprintf("%x", sum[:4])
}

// show returns a row for the reader. A missing row is written as nil.
func show(t table, n int) string {
	value, there := t[n]
	if !there {
		return "nil"
	}
	return fmt.Sprintf("%q", value)
}

type comparison struct {
	old, fresh table
	asked      int
}

func (c *comparison) differ(low, high int) []int {
	c.asked++
	if total(c.old, low, high) == total(c.fresh, low, high) {
		return nil
	}
	if high-low == 1 {
		return []int{low}
	}
	middle := (low + high) / 2
	return append(c.differ(low, middle), c.differ(middle, high)...)
}

func main() {
	old := table{}
	for n := range 4096 {
		old[n] = fmt.Sprintf("person %d", n)
	}
	fresh := maps.Clone(old)
	fresh[1500] = "person 15OO" // letters in place of zeros
	fresh[1501] = ""
	delete(fresh, 4000)

	fmt.Println("count of rows:", len(old), "and", len(fresh))
	fmt.Println("all in one sum:", total(old, 0, 4096), "and", total(fresh, 0, 4096))
	c := comparison{old: old, fresh: fresh}
	rows := c.differ(0, 4096)
	fmt.Println("different rows:", strings.ReplaceAll(fmt.Sprint(rows), " ", ", "))
	fmt.Println("sums compared :", c.asked, "instead of", len(old), "rows sent over the network")
	for _, n := range rows {
		fmt.Printf("  %d: %s and %s\n", n, show(old, n), show(fresh, n))
	}
}
