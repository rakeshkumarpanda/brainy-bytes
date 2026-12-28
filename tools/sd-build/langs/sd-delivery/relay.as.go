//== starter
// carry returns two lists: what is in the log, and what a reader with an inbox has handled.
func carry(notes []int, batch int, crashes ...int) [2][]int {
	log, handled := []int{}, []int{}
	// your code here
	return [2][]int{log, handled}
}
//== solution
import "slices"

// carry returns two lists: what is in the log, and what a reader with an inbox has handled.
func carry(notes []int, batch int, crashes ...int) [2][]int {
	log, handled := []int{}, []int{}
	for round := 1; len(notes) > 0; round++ {
		some := notes[:min(batch, len(notes))]
		log = append(log, some...)
		if !slices.Contains(crashes, round) {
			notes = notes[len(some):]
		}
	}
	inbox := map[int]bool{}
	for _, event := range log {
		if !inbox[event] {
			inbox[event] = true
			handled = append(handled, event)
		}
	}
	return [2][]int{log, handled}
}
//== tests
carry([]int{1, 2, 3}, 2)
carry([]int{1, 2, 3}, 2, 1)
carry([]int{1, 2, 3}, 3, 1, 2)
carry([]int{5, 6}, 1, 2)
carry(nil, 2, 1)
