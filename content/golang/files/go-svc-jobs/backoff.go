package main

import (
	"fmt"
	"time"
)

func main() {
	total := time.Duration(0)
	for n := 1; n <= 24; n++ {
		wait := time.Duration(n*n*n*n) * time.Second
		total += wait
		if n <= 6 || n == 10 || n == 24 {
			fmt.Printf("after failure %2d wait %-10v all together %v\n", n, wait, total)
		}
	}
	fmt.Printf("25 tries end after %.1f days\n", total.Hours()/24)
}
