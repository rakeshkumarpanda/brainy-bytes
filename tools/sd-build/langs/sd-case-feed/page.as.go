//== starter
// top stands for "begin at the top", where the Python version has None.
const top = 1 << 62

// both puts the two results of page into one list, so that the tests can print them.
func both(posts []int, bookmark *int) []any { return []any{posts, bookmark} }

// page returns a pointer as the bookmark, because nil can then say that nothing older is left.
func page(lists [][]int, size, before int) ([]int, *int) {
	// your code here
	return []int{}, nil
}
//== solution
import "slices"

// top stands for "begin at the top", where the Python version has None.
const top = 1 << 62

// both puts the two results of page into one list, so that the tests can print them.
func both(posts []int, bookmark *int) []any { return []any{posts, bookmark} }

// page returns a pointer as the bookmark, because nil can then say that nothing older is left.
func page(lists [][]int, size, before int) ([]int, *int) {
	all := []int{}
	for _, list := range lists {
		all = append(all, list...)
	}
	slices.Sort(all)
	slices.Reverse(all)
	out := []int{}
	for _, n := range slices.Compact(all) { // Compact keeps one of several equal neighbours
		if n >= before {
			continue
		}
		if len(out) == size {
			return out, &out[size-1]
		}
		out = append(out, n)
	}
	return out, nil
}
//== tests
both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, top))
both(page([][]int{{98, 91, 80}, {95, 90}, {99, 70}}, 4, 91))
both(page([][]int{{5, 4, 3}, {5, 4}}, 2, top))
both(page([][]int{{5, 4}, {5, 4}}, 2, top))
both(page(nil, 3, top))
