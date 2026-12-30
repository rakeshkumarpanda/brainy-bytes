//== starter
// place returns the number of a machine for each pod, and nil for a pod without a place.
func place(nodes, pods []int) []any {
	// your code here
	return []any{}
}
//== solution
import "slices"

// place returns the number of a machine for each pod, and nil for a pod without a place.
func place(nodes, pods []int) []any {
	free := slices.Clone(nodes)
	result := []any{}
	for _, need := range pods {
		best := -1
		for i := range free {
			if best < 0 || free[i] > free[best] { // the first of equal machines stays the best
				best = i
			}
		}
		if best < 0 || free[best] < need {
			result = append(result, nil)
			continue
		}
		free[best] -= need
		result = append(result, best)
	}
	return result
}
//== tests
place([]int{4000, 4000}, []int{1000, 1000, 3000, 3000})
place([]int{4000, 4000, 4000}, []int{1000, 1500, 1000, 1000, 1500, 1000, 3000})
place(nil, []int{100})
place([]int{500}, []int{500, 1})
