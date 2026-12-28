//== starter
func mayVote(voter, candidate []int) bool {
	// your code here
	return true
}

func commit(leader, stored []int, term int) int {
	// your code here
	return 0
}
//== solution
func lastTerm(log []int) int {
	if len(log) == 0 {
		return 0
	}
	return log[len(log)-1]
}

func mayVote(voter, candidate []int) bool {
	if lastTerm(voter) != lastTerm(candidate) {
		return lastTerm(candidate) > lastTerm(voter)
	}
	return len(candidate) >= len(voter)
}

func commit(leader, stored []int, term int) int {
	need := len(stored)/2 + 1
	for position := len(leader); position > 0; position-- {
		copies := 0
		for _, s := range stored {
			if s >= position {
				copies++
			}
		}
		if copies >= need && leader[position-1] == term {
			return position
		}
	}
	return 0
}
//== tests
mayVote([]int{1, 1, 2}, []int{1, 1, 1, 1})
mayVote([]int{1, 1, 2}, []int{1, 1, 2})
mayVote([]int{}, []int{})
commit([]int{1, 1, 2, 2}, []int{4, 3, 3, 1, 1}, 2)
commit([]int{1, 2}, []int{2, 2, 2, 1, 1}, 3)
commit([]int{1, 2, 3}, []int{3, 3, 3, 1, 1}, 3)
commit([]int{1, 1}, []int{2, 2, 1, 1}, 1)
