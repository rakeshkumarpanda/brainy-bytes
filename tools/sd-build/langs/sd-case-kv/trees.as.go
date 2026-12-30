//== starter
// both puts the two results of compare into one list, so that the tests can print them.
func both(boxes []int, compared int) []any { return []any{boxes, compared} }

func compare(a, b []string) (boxes []int, compared int) {
	// your code here
	return []int{}, 0
}
//== solution
import "slices"

// both puts the two results of compare into one list, so that the tests can print them.
func both(boxes []int, compared int) []any { return []any{boxes, compared} }

func tree(level []string) [][]string {
	levels := [][]string{level}
	for len(level) > 1 {
		var above []string
		for i := 0; i < len(level); i += 2 {
			above = append(above, "("+level[i]+level[i+1]+")")
		}
		level = above
		levels = append(levels, level)
	}
	slices.Reverse(levels) // the top comes first
	return levels
}

func compare(a, b []string) (boxes []int, compared int) {
	left, right := tree(a), tree(b)
	look := []int{0}
	for depth := range left {
		compared += len(look)
		boxes = []int{}
		for _, i := range look {
			if left[depth][i] != right[depth][i] {
				boxes = append(boxes, i)
			}
		}
		look = nil
		for _, i := range boxes {
			look = append(look, 2*i, 2*i+1)
		}
	}
	return boxes, compared
}
//== tests
both(compare([]string{"a", "b", "c", "d", "e", "f", "g", "h"}, []string{"a", "b", "c", "d", "X", "f", "g", "h"}))
both(compare([]string{"a", "b", "c", "d", "e", "f", "g", "h"}, []string{"a", "b", "c", "d", "e", "f", "g", "h"}))
both(compare([]string{"a", "b", "c", "d"}, []string{"X", "b", "c", "d"}))
both(compare([]string{"a", "b", "c", "d"}, []string{"X", "b", "c", "Y"}))
both(compare([]string{"a"}, []string{"b"}))
