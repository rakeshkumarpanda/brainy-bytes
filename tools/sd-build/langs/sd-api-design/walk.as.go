//== starter
type row [2]int // the second and the id

// page returns the rows of this page and the cursor for the next one as a pair. The cursor is nil if nothing follows.
func page(rows []row, size int, cursor *row) [2]any {
	some := []row{}
	next := &row{0, 0}
	// your code here. The parameter cursor is nil for the first page
	return [2]any{some, next}
}
//== solution
import (
	"cmp"
	"slices"
)

type row [2]int // the second and the id

func newestFirst(a, b row) int {
	return cmp.Or(cmp.Compare(b[0], a[0]), cmp.Compare(b[1], a[1])) // the id decides if the seconds are equal
}

// page returns the rows of this page and the cursor for the next one as a pair. The cursor is nil if nothing follows.
func page(rows []row, size int, cursor *row) [2]any {
	behind := []row{}
	for _, r := range rows {
		if cursor == nil || newestFirst(*cursor, r) < 0 {
			behind = append(behind, r)
		}
	}
	slices.SortFunc(behind, newestFirst)
	if len(behind) <= size {
		return [2]any{behind, nil}
	}
	some := behind[:size]
	return [2]any{some, some[size-1]}
}
//== tests
page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, nil)
page([]row{{5, 7}, {5, 6}, {5, 5}, {4, 4}}, 2, &row{5, 6})
page([]row{{4, 4}, {5, 5}, {9, 8}, {5, 6}, {5, 7}}, 2, &row{5, 6})
page([]row{{1, 1}, {2, 2}, {3, 3}}, 2, nil)
page([]row{{1, 1}}, 3, &row{1, 1})
page([]row{}, 3, nil)
