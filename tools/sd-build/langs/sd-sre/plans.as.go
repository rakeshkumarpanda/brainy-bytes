//== starter
type write struct {
	plan   int
	action string
}

// both puts the two results of apply into one list, so that the tests can print them.
func both(active int, deleted []int) []any { return []any{active, deleted} }

func apply(writes []write) (active int, deleted []int) {
	deleted = []int{} // not nil, so that an empty result is printed as []
	// your code here
	return -1, deleted
}
//== solution
import "slices"

type write struct {
	plan   int
	action string
}

// both puts the two results of apply into one list, so that the tests can print them.
func both(active int, deleted []int) []any { return []any{active, deleted} }

func apply(writes []write) (active int, deleted []int) {
	deleted = []int{} // not nil, so that an empty result is printed as []
	known := map[int]bool{}
	for _, w := range writes {
		if w.action == "set" {
			known[w.plan] = true
			active = max(active, w.plan)
			continue
		}
		for plan := range known {
			if plan < w.plan && plan != active {
				delete(known, plan)
				deleted = append(deleted, plan)
			}
		}
	}
	slices.Sort(deleted)
	return active, slices.Compact(deleted)
}
//== tests
both(apply([]write{{1, "set"}, {4, "set"}, {2, "set"}, {4, "clean"}}))
both(apply([]write{{1, "set"}, {3, "clean"}}))
both(apply([]write{{2, "set"}, {1, "set"}}))
both(apply(nil))
both(apply([]write{{1, "set"}, {2, "set"}, {3, "set"}, {3, "clean"}, {5, "set"}, {5, "clean"}}))
