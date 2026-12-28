//== starter
// One missing part is [3]int{number, start, length}. Return an empty list and not nil when nothing is missing.
func plan(size, wanted int, done []int) [][3]int {
	// your code here
	return [][3]int{{0, 0, 0}}
}
//== solution
// One missing part is [3]int{number, start, length}. Return an empty list and not nil when nothing is missing.
func plan(size, wanted int, done []int) [][3]int {
	part := max(wanted, 5, (size+9_999)/10_000) // the last one is rounded up
	have := map[int]bool{}
	for _, number := range done {
		have[number] = true
	}
	missing := [][3]int{}
	number := 1
	for start := 0; start < size; start += part {
		if !have[number] {
			missing = append(missing, [3]int{number, start, min(part, size-start)})
		}
		number++
	}
	return missing
}
//== tests
plan(22, 10, []int{})
plan(22, 10, []int{1, 3})
plan(12, 1, []int{})
plan(200000, 5, func() (done []int) { for n := 2; n <= 10000; n++ { done = append(done, n) }; return done }())
plan(10, 5, []int{1, 2})
