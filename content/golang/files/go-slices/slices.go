package main

import "fmt"

func main() {
	nums := []int{10, 20, 30, 40, 50}
	mid := nums[1:4]
	fmt.Println(mid, len(mid), cap(mid))

	mid[0] = 99
	fmt.Println(nums)

	var empty []int
	fmt.Println(empty == nil, len(empty))

	scores := make([]int, 3, 10)
	fmt.Println(scores, len(scores), cap(scores))
}
