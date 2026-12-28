//== starter
func gcra(times []int, step, size int) []int {
	// your code here. Begin with waits := []int{}, because nil is not an empty list in JSON
	return []int{-1}
}
//== solution
func gcra(times []int, step, size int) []int {
	due := 0
	tolerance := (size - 1) * step
	waits := []int{}
	for _, now := range times {
		start := max(due, now)
		ahead := start - now
		if ahead <= tolerance {
			due = start + step
			waits = append(waits, 0)
		} else {
			waits = append(waits, ahead-tolerance)
		}
	}
	return waits
}
//== tests
gcra([]int{0, 0, 0, 0, 0, 1000, 2000}, 2000, 4)
gcra([]int{0, 100, 200}, 200, 1)
gcra([]int{0, 0, 0}, 200, 2)
gcra([]int{}, 200, 2)
gcra([]int{5000, 5000, 9000}, 1000, 1)
