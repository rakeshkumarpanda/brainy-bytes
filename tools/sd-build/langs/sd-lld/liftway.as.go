//== starter
func visits(floor int, calls []int) []any {
	// your code here. Return []any{order, way}
	return []any{[]int{}, -1}
}
//== solution
import "slices"

func visits(floor int, calls []int) []any {
	waiting := slices.Clone(calls)
	slices.Sort(waiting)
	waiting = slices.Compact(waiting) // each floor once
	order, below, above := []int{}, []int{}, []int{}
	for _, f := range waiting {
		if f < floor {
			below = append(below, f)
		} else if f > floor {
			above = append(above, f)
		} else {
			order = append(order, f)
		}
	}
	slices.Reverse(below) // the lower part is visited from high to low
	if len(below) > 0 && (len(above) == 0 || floor-below[0] <= above[0]-floor) {
		order = append(append(order, below...), above...)
	} else {
		order = append(append(order, above...), below...)
	}
	way, at := 0, floor
	for _, f := range order {
		way += max(f-at, at-f)
		at = f
	}
	return []any{order, way}
}
//== tests
visits(3, []int{5, 2, 8, 1})
visits(4, []int{7, 1, 5})
visits(5, []int{6, 4, 5, 6})
visits(2, nil)
