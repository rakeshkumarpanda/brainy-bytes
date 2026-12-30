//== starter
// NoID stands in the list where no id could be made.
const NoID = -1

func MakeIDs(times []int, machine, patience int) []int {
	// your code here
	return []int{}
}

// show puts nil in the place of NoID, so that the tests can print it.
func show(ids []int) []any {
	out := []any{}
	for _, id := range ids {
		if id == NoID {
			out = append(out, nil)
		} else {
			out = append(out, id)
		}
	}
	return out
}

func repeat(x, n int) []int {
	out := []int{}
	for range n {
		out = append(out, x)
	}
	return out
}

func lastThree(ids []int) []int { return ids[max(0, len(ids)-3):] }

func different(ids []int) int {
	seen := map[int]bool{}
	for _, id := range ids {
		seen[id] = true
	}
	return len(seen)
}
//== solution
// NoID stands in the list where no id could be made.
const NoID = -1

func MakeIDs(times []int, machine, patience int) []int {
	last, counter, out := -1, 0, []int{}
	for _, now := range times {
		if last-now > patience {
			out = append(out, NoID)
			continue
		}
		if now > last {
			last, counter = now, 0
		} else {
			counter++
			if counter == 16 {
				last, counter = last+1, 0
			}
		}
		out = append(out, last*1024+machine*16+counter)
	}
	return out
}

// show puts nil in the place of NoID, so that the tests can print it.
func show(ids []int) []any {
	out := []any{}
	for _, id := range ids {
		if id == NoID {
			out = append(out, nil)
		} else {
			out = append(out, id)
		}
	}
	return out
}

func repeat(x, n int) []int {
	out := []int{}
	for range n {
		out = append(out, x)
	}
	return out
}

func lastThree(ids []int) []int { return ids[max(0, len(ids)-3):] }

func different(ids []int) int {
	seen := map[int]bool{}
	for _, id := range ids {
		seen[id] = true
	}
	return len(seen)
}
//== tests
show(MakeIDs([]int{5, 5, 6}, 3, 0))
show(MakeIDs([]int{10, 8, 10}, 0, 5))
show(MakeIDs([]int{10, 2, 11}, 0, 5))
lastThree(MakeIDs(repeat(1, 18), 1, 1))
different(MakeIDs(repeat(1, 100), 1, 99))
