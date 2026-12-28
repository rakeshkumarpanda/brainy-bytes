// 3.1 Database basics for design
// Program "levels" in Go, from the Brainy Bytes System Design subject.
// Run it with go run levels.go.

// How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
package main

import "fmt"

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	const rowsPerPage = 110 // rows of our customer table that fit into one page of 8 KB
	const fanOut = 200      // entries that fit into one page of the index

	fmt.Println("        rows   pages in a scan   index levels   pages with the index")
	for _, rows := range []int{1_000, 1_000_000, 1_000_000_000} {
		scan := (rows + rowsPerPage - 1) / rowsPerPage // divide and round up
		levels, reach := 1, fanOut
		for reach < rows { // every level multiplies the reach by the fan out
			reach *= fanOut
			levels++
		}
		fmt.Printf("%12s %17s %14d %22d\n", thousands(rows), thousands(scan), levels, levels+1)
	}
}
