package main

import "fmt"

func main() {
	scores := []int{12, 7, 15}
	total := 0
	for i := 0; i < 4; i++ { // the slice has only 3 items
		total += scores[i]
	}
	fmt.Println("Total:", total)
}
