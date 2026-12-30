//== starter
func serve(jobs map[string][]int, weight map[string]int, n int) []int {
	// your code here. Return an empty slice and not nil if nothing is served
	return []int{-1}
}
//== solution
import "sort"

func serve(jobs map[string][]int, weight map[string]int, n int) []int {
	left, names := map[string][]int{}, []string{}
	for tenant, line := range jobs {
		left[tenant] = line // only the copy of the slice header changes, so jobs stays as it is
		names = append(names, tenant)
	}
	sort.Strings(names)
	out := []int{}
	for more := true; more; {
		more = false
		for _, tenant := range names {
			turns, known := weight[tenant]
			if !known {
				turns = 1
			}
			take := min(turns, len(left[tenant]), n-len(out))
			out = append(out, left[tenant][:take]...)
			left[tenant] = left[tenant][take:]
			more = more || take > 0
		}
	}
	return out
}
//== tests
serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10}, "b": {20, 21}}, map[string]int{}, 99)
serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10, 11}}, map[string]int{"w": 3}, 99)
serve(map[string][]int{"w": {1, 2, 3, 4, 5}, "a": {10, 11}}, map[string]int{"w": 3}, 4)
serve(map[string][]int{"a": {}, "b": {7}}, map[string]int{}, 5)
serve(map[string][]int{}, map[string]int{}, 5)
serve(map[string][]int{"a": {1, 2}}, map[string]int{}, 0)
