package main

import (
	"fmt"
	"slices"
)

func main() {
	prices := []int{250, 99, 400, 99, 120}
	fmt.Println(slices.Contains(prices, 400), slices.Index(prices, 99))
	fmt.Println(slices.Max(prices), slices.Min(prices))

	sorted := slices.Clone(prices)
	slices.Sort(sorted)
	fmt.Println(sorted, prices)

	i, found := slices.BinarySearch(sorted, 250)
	fmt.Println(i, found)

	sorted = slices.Compact(sorted)
	slices.Reverse(sorted)
	fmt.Println(sorted)

	sorted = slices.Delete(sorted, 0, 1)
	fmt.Println(sorted)
}
