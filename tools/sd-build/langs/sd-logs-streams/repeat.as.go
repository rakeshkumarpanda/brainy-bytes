//== starter
func handled(total, every int, crashes ...int) []int {
	times := make([]int, total)
	// your code here
	return times
}
//== solution
func handled(total, every int, crashes ...int) []int {
	times := make([]int, total)
	saved := 0
	for run := 0; run <= len(crashes); run++ {
		crash := -1 // the last run never crashes
		if run < len(crashes) {
			crash = crashes[run]
		}
		place := saved
		for done := 1; place < total; done++ {
			times[place]++
			place++
			if done == crash {
				break // the work is done, and the place is not saved yet
			}
			if done%every == 0 {
				saved = place
			}
			if place == total {
				return times
			}
		}
	}
	return times
}
//== tests
handled(5, 2)
handled(5, 2, 3)
handled(6, 3, 2, 2)
handled(6, 1, 2)
handled(4, 10, 4, 4)
handled(3, 2, 9)
