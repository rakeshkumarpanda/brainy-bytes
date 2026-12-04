package main

import "fmt"

func main() {
	var marks [3]int
	marks[0] = 90
	fmt.Println(marks, len(marks))

	days := [...]string{"Mon", "Tue", "Wed"}
	copyOf := days
	copyOf[0] = "Sun"
	fmt.Println(days, copyOf)

	grid := [2][3]int{{1, 2, 3}, {4, 5, 6}}
	fmt.Println(grid[1][2])
}
