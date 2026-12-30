//== starter
import "fmt"

type table map[int]string

// both puts the two results of differing into one list, so that the tests can print them.
func both(ids []int, compared int) []any { return []any{append([]int{}, ids...), compared} }

// numbered is used by the last test: the rows from 0 up to end, without one of them.
func numbered(end, without int) table {
	t := table{}
	for n := range end {
		if n != without {
			t[n] = fmt.Sprint("row ", n)
		}
	}
	return t
}

func differing(old, fresh table, low, high int) (ids []int, compared int) {
	// your code here. No row holds an empty text, so a missing row and "" may count as the same
	return nil, 0
}
//== solution
import "fmt"

type table map[int]string

// both puts the two results of differing into one list, so that the tests can print them.
func both(ids []int, compared int) []any { return []any{append([]int{}, ids...), compared} }

// numbered is used by the last test: the rows from 0 up to end, without one of them.
func numbered(end, without int) table {
	t := table{}
	for n := range end {
		if n != without {
			t[n] = fmt.Sprint("row ", n)
		}
	}
	return t
}

func equal(old, fresh table, low, high int) bool {
	for n := low; n < high; n++ {
		if old[n] != fresh[n] {
			return false
		}
	}
	return true
}

func differing(old, fresh table, low, high int) (ids []int, compared int) {
	if equal(old, fresh, low, high) {
		return nil, 1
	}
	if high-low == 1 {
		return []int{low}, 1
	}
	middle := (low + high) / 2
	left, a := differing(old, fresh, low, middle)
	right, b := differing(old, fresh, middle, high)
	return append(left, right...), a + b + 1
}
//== tests
both(differing(table{1: "a"}, table{1: "a"}, 0, 8))
both(differing(table{1: "a"}, table{1: "b"}, 0, 8))
both(differing(table{}, table{5: "x", 6: "y"}, 0, 8))
both(differing(table{3: "a"}, table{}, 3, 4))
both(differing(numbered(1024, -1), numbered(1024, 700), 0, 1024))
