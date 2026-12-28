// 4.3 Consistency: what readers may expect
// Program "cap" in Go, from the Brainy Bytes System Design subject.
// Run it with go run cap.go.

// A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
package main

import (
	"fmt"
	"slices"
)

const cutFrom, cutTo = 20, 30 // the seconds of the cut
const big, small = 0, 1       // the two sides

type change struct{ second, n int } // when it was made, and its number

func day(refuse bool) (served, refused, conflicts int) {
	perSecond := [2]int{7, 3}
	var sides [2][5]change // the last change of each of 5 records, on both sides
	n := 0
	for second := range 60 {
		apart := cutFrom <= second && second < cutTo
		if second == cutTo { // the line is back: compare and join
			for record := range 5 {
				a, b := sides[big][record], sides[small][record]
				if a.n != b.n && a.second >= cutFrom && b.second >= cutFrom {
					conflicts++
				}
				if b.n > a.n {
					a = b
				}
				sides[big][record], sides[small][record] = a, a // the newest change wins
			}
		}
		for side, count := range perSecond {
			for range count {
				n++
				record := n % 5
				if apart && refuse && side == small {
					refused++ // this side has no majority
					continue
				}
				served++
				sides[side][record] = change{second, n}
				if !apart {
					sides[1-side][record] = change{second, n} // the other side hears it at once
				}
			}
		}
	}
	return served, refused, conflicts
}

func main() {
	served, refused, conflicts := day(true)
	fmt.Printf("the minority refuses:   served %d, refused %d, records in conflict %d\n", served, refused, conflicts)
	served, refused, conflicts = day(false)
	fmt.Printf("both sides go on:       served %d, refused %d, records in conflict %d\n", served, refused, conflicts)

	fmt.Println()
	fmt.Println("no cut at all: how long does one write take?")
	toCopy := []int{2, 70, 140} // ms there and back to each of three copies
	slices.Sort(toCopy)
	fmt.Println("  answer after the nearest copy:", toCopy[0], "ms")
	fmt.Println("  answer after a majority:      ", toCopy[1], "ms")
}
