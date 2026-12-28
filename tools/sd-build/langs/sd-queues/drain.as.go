//== starter
func drain(arrivals []int, capacity int) [2]int {
	// your code here. Return two numbers: the largest number of jobs, then the minutes
	return [2]int{0, 0}
}
//== solution
func drain(arrivals []int, capacity int) [2]int {
	waiting, largest, minutes := 0, 0, 0
	for _, arrive := range arrivals {
		waiting += arrive - capacity
		if waiting < 0 {
			waiting = 0
		}
		if waiting > largest {
			largest = waiting
		}
		if waiting > 0 {
			minutes++
		}
	}
	return [2]int{largest, minutes}
}
//== tests
drain([]int{40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100)
drain([]int{10, 10}, 10)
drain([]int{5, 5, 5}, 4)
drain([]int{}, 5)
drain([]int{2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4)
