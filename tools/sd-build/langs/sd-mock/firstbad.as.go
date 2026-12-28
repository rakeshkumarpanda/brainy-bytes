//== starter
func firstBad(n int, isBad func(version int) bool) (version, calls int) {
	// your code here
	return 0, 0
}

// both puts the two results into one list, so that a test can compare them.
func both(a, b int) []int { return []int{a, b} }
//== solution
func firstBad(n int, isBad func(version int) bool) (version, calls int) {
	low, high := 1, n+1
	for low < high {
		middle := (low + high) / 2
		calls++
		if isBad(middle) {
			high = middle
		} else {
			low = middle + 1
		}
	}
	if low > n {
		return 0, calls
	}
	return low, calls
}

// both puts the two results into one list, so that a test can compare them.
func both(a, b int) []int { return []int{a, b} }
//== tests
both(firstBad(8, func(v int) bool { return v >= 6 }))
both(firstBad(1000, func(v int) bool { return v >= 731 }))
both(firstBad(8, func(v int) bool { return false }))
both(firstBad(8, func(v int) bool { return true }))
both(firstBad(1, func(v int) bool { return true }))
