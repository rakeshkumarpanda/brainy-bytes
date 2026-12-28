//== starter
type plan map[string][]int // member -> its partitions

func rebalance(old plan, members []string, partitions int) plan {
	result := plan{}
	// your code here
	for _, m := range members {
		result[m] = []int{} // an empty slice and not nil, so it is printed as []
	}
	return result
}
//== solution
import "slices"

type plan map[string][]int // member -> its partitions

func rebalance(old plan, members []string, partitions int) plan {
	count := map[string]int{}
	for i, m := range members {
		count[m] = partitions / len(members)
		if i < partitions%len(members) {
			count[m]++
		}
	}
	result := plan{}
	taken := make([]bool, partitions)
	for _, m := range members { // first everybody keeps what fits
		mine := append([]int{}, old[m]...)
		slices.Sort(mine)
		mine = mine[:min(count[m], len(mine))]
		for _, p := range mine {
			taken[p] = true
		}
		result[m] = mine
	}
	next := 0
	for _, m := range members { // and then the free ones are dealt out
		for len(result[m]) < count[m] {
			for taken[next] {
				next++
			}
			result[m] = append(result[m], next)
			taken[next] = true
		}
		slices.Sort(result[m])
	}
	return result
}
//== tests
rebalance(plan{}, []string{"a"}, 4)
rebalance(plan{"a": {0, 1, 2, 3}}, []string{"a", "b"}, 4)
rebalance(plan{"a": {0, 1}, "b": {2, 3}}, []string{"b"}, 4)
rebalance(plan{"a": {0, 1}, "b": {2, 3}}, []string{"a", "b", "c"}, 4)
rebalance(plan{"a": {0}, "b": {1}}, []string{"a", "b", "c"}, 2)
rebalance(plan{"a": {0, 3}, "b": {1, 4}, "c": {2, 5}}, []string{"a", "c"}, 6)
