//== starter
func nextStep(wanted, surge, missing, old, newReady, newStarting int) (stop, start int) {
	// your code here
	return 0, 0
}

// both puts the two results into one list, so that a test can compare them.
func both(a, b int) []int { return []int{a, b} }
//== solution
func nextStep(wanted, surge, missing, old, newReady, newStarting int) (stop, start int) {
	stop = max(0, min(old, old+newReady-(wanted-missing)))
	left := old - stop
	fresh := newReady + newStarting
	start = max(0, min(wanted-fresh, wanted+surge-left-fresh))
	return stop, start
}

// both puts the two results into one list, so that a test can compare them.
func both(a, b int) []int { return []int{a, b} }
//== tests
both(nextStep(4, 1, 0, 4, 0, 0))
both(nextStep(4, 1, 0, 4, 0, 1))
both(nextStep(4, 1, 0, 4, 1, 0))
both(nextStep(4, 0, 1, 4, 0, 0))
both(nextStep(4, 1, 0, 1, 4, 0))
