//== starter
func pick(a, b int, openNow, errors []int, penalty int) int {
	// your code here
	return b
}
//== solution
func pick(a, b int, openNow, errors []int, penalty int) int {
	scoreA := openNow[a] + errors[a]*penalty
	scoreB := openNow[b] + errors[b]*penalty
	if scoreA <= scoreB {
		return a
	}
	return b
}
//== tests
pick(0, 1, []int{3, 5}, []int{0, 0}, 10)
pick(0, 1, []int{0, 5}, []int{2, 0}, 10)
pick(1, 0, []int{4, 4}, []int{0, 0}, 10)
pick(2, 0, []int{1, 9, 0}, []int{0, 0, 1}, 0)
