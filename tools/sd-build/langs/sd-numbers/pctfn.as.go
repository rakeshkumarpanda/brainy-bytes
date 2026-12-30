//== starter
func percentile(values []int, p int) int {
	// your code here
	return 0
}
//== solution
import (
	"math"
	"slices"
)

func percentile(values []int, p int) int {
	ordered := slices.Clone(values)
	slices.Sort(ordered)
	rank := int(math.Ceil(float64(p*len(ordered)) / 100))
	if rank < 1 {
		rank = 1
	}
	return ordered[rank-1]
}
//== tests
percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)
percentile([]int{12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)
percentile([]int{5, 1, 3}, 99)
percentile([]int{7, 9}, 0)
