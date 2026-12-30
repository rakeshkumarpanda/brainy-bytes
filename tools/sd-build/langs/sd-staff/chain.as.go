//== starter
type piece struct {
	weeks int
	needs []string
}

// programme returns -1 as the end if pieces wait for each other in a circle.
func programme(work map[string]piece) (end int, critical []string) {
	// your code here
	return 99, []string{}
}

// both puts the two results into one list, so that a test can compare them. The tests print -1 as null.
func both(end int, critical []string) []any {
	if end == -1 {
		return []any{nil, critical}
	}
	return []any{end, critical}
}
//== solution
import "slices"

type piece struct {
	weeks int
	needs []string
}

// programme returns -1 as the end if pieces wait for each other in a circle.
func programme(work map[string]piece) (end int, critical []string) {
	critical = []string{}
	ends := map[string]int{}
	var order []string // needs always stand before the piece that waits for them
	for len(order) < len(work) {
		before := len(order)
		for n, p := range work {
			if _, done := ends[n]; done {
				continue
			}
			start, ready := 0, true
			for _, x := range p.needs {
				e, done := ends[x]
				start = max(start, e)
				ready = ready && done
			}
			if ready {
				ends[n] = start + p.weeks
				end = max(end, ends[n])
				order = append(order, n)
			}
		}
		if len(order) == before {
			return -1, critical
		}
	}
	latest := map[string]int{}
	for _, n := range order {
		latest[n] = end
	}
	slices.Reverse(order)
	for _, n := range order {
		for _, x := range work[n].needs {
			latest[x] = min(latest[x], latest[n]-work[n].weeks)
		}
		if latest[n] == ends[n] { // all pieces that wait for n have been looked at before
			critical = append(critical, n)
		}
	}
	slices.Sort(critical)
	return end, critical
}

// both puts the two results into one list, so that a test can compare them. The tests print -1 as null.
func both(end int, critical []string) []any {
	if end == -1 {
		return []any{nil, critical}
	}
	return []any{end, critical}
}
//== tests
both(programme(map[string]piece{"a": {4, nil}, "b": {6, []string{"a"}}, "c": {9, []string{"a"}}, "d": {5, []string{"b"}}, "e": {3, []string{"c", "d"}}}))
both(programme(map[string]piece{"end": {1, []string{"x", "y"}}, "x": {2, nil}, "y": {2, nil}}))
both(programme(map[string]piece{"a": {1, []string{"b"}}, "b": {1, []string{"a"}}}))
both(programme(nil))
