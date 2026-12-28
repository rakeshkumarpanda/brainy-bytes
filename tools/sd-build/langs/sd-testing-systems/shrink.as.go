//== starter
func shrink(numbers []int, fails func(list []int) bool) []int {
	// Be careful: append can write into the list that you still need. Begin the shorter list with []int{}.
	return numbers
}

func hasTwins(list []int) bool {
	seen := map[int]bool{}
	for _, x := range list {
		if seen[x] {
			return true
		}
		seen[x] = true
	}
	return false
}

func hasLarge(list []int) bool {
	for _, x := range list {
		if x > 20 {
			return true
		}
	}
	return false
}

func sumIs11(list []int) bool {
	sum := 0
	for _, x := range list {
		sum += x
	}
	return sum == 11
}

func always(list []int) bool {
	return true
}
//== solution
func shrink(numbers []int, fails func(list []int) bool) []int {
	now, i := numbers, 0
	for i < len(now) {
		shorter := append([]int{}, now[:i]...)
		shorter = append(shorter, now[i+1:]...)
		if fails(shorter) {
			now = shorter
		} else {
			i++
		}
	}
	return now
}

func hasTwins(list []int) bool {
	seen := map[int]bool{}
	for _, x := range list {
		if seen[x] {
			return true
		}
		seen[x] = true
	}
	return false
}

func hasLarge(list []int) bool {
	for _, x := range list {
		if x > 20 {
			return true
		}
	}
	return false
}

func sumIs11(list []int) bool {
	sum := 0
	for _, x := range list {
		sum += x
	}
	return sum == 11
}

func always(list []int) bool {
	return true
}
//== tests
shrink([]int{17, 4, 23, 9, 4, 12}, hasTwins)
shrink([]int{1, 30, 2, 40}, hasLarge)
shrink([]int{5, 6}, sumIs11)
shrink([]int{1, 2, 3}, always)
