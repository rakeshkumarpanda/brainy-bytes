// 3.3 Logs, LSM trees and B-trees
// Program "trees" in Go, from the Brainy Bytes System Design subject.
// Run it with go run trees.go.

// How many levels does a tree of pages need, and what do the two kinds of engine write?
package main

import "fmt"

const page = 8192

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

// levels returns the number of entries in a page and the number of levels.
func levels(rows, entry int) (int, int) {
	perPage := page * 7 / 10 / entry // entries that fit into one page that is 70 percent full
	pages, depth := rows, 0
	for pages > 1 {
		pages = (pages + perPage - 1) / perPage // divide and round up
		depth++
	}
	return perPage, depth
}

func main() {
	for _, rows := range []int{1_000_000, 1_000_000_000} {
		for _, entry := range []int{20, 100} {
			fan, depth := levels(rows, entry)
			fmt.Printf("%13s rows, %3d bytes per entry: %3d per page, %d levels\n", thousands(rows), entry, fan, depth)
		}
	}

	fmt.Println()
	const row = 100.0            // a small row of 100 bytes is changed
	const btree = 2*page + 2*row // worst case: the page in full in the log, and once in its place
	fmt.Printf("B-tree, one lonely change in a page: %.0f bytes written for each byte\n", btree/row)
	fmt.Printf("B-tree, 40 changes in the same page: %.0f bytes\n", (2*page+40*row)/(40*row))
	lsm := 0
	for _, part := range []int{1, 1, 2, 10, 10, 10} { // log, first file, small merge, then three levels of tenfold size
		lsm += part
	}
	fmt.Printf("LSM tree with levels up to 512 GB:   %d bytes\n", lsm)
}
