package main

import (
	"fmt"
	"sort"
)

func average(ms []int) int {
	sum := 0
	for _, m := range ms {
		sum += m
	}
	return sum / len(ms)
}

func p95(ms []int) int {
	s := append([]int(nil), ms...)
	sort.Ints(s)
	return s[len(s)*95/100-1]
}

func main() {
	var ms []int
	for i := 0; i < 100; i++ {
		if i%13 == 0 { // 8 slow requests
			ms = append(ms, 800)
		} else {
			ms = append(ms, 20)
		}
	}
	fmt.Println(average(ms), p95(ms))
}
