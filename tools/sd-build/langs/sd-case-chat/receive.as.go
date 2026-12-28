//== starter
// all puts the three results of receive into one list, so that the tests can print them.
func all(shown []int, have int, missing []int) []any { return []any{shown, have, missing} }

func receive(have int, incoming []int) (shown []int, newHave int, missing []int) {
	// your code here
	return []int{}, -1, []int{}
}
//== solution
// all puts the three results of receive into one list, so that the tests can print them.
func all(shown []int, have int, missing []int) []any { return []any{shown, have, missing} }

func receive(have int, incoming []int) (shown []int, newHave int, missing []int) {
	shown, missing = []int{}, []int{}
	waiting := map[int]bool{}
	top := have
	for _, n := range incoming {
		if n <= have || waiting[n] {
			continue
		}
		waiting[n] = true
		top = max(top, n)
		for waiting[have+1] {
			have++
			delete(waiting, have)
			shown = append(shown, have)
		}
	}
	for n := have + 1; n < top; n++ {
		if !waiting[n] {
			missing = append(missing, n)
		}
	}
	return shown, have, missing
}
//== tests
all(receive(50, []int{51, 52, 53}))
all(receive(50, []int{52, 51, 52, 54}))
all(receive(50, []int{49, 50}))
all(receive(0, []int{3, 2, 5}))
all(receive(0, []int{3, 2, 1}))
