//== starter
func Add(regs []int, bits string, b int) []int {
	// your code here
	return regs
}

func Merge(x, y []int) []int {
	// your code here
	return x
}

func Estimate(regs []int, alpha float64) float64 {
	// your code here
	return 0
}
//== solution
import (
	"math"
	"slices"
	"strings"
)

func Add(regs []int, bits string, b int) []int {
	i := 0
	for _, bit := range bits[:b] {
		i = 2*i + int(bit-'0')
	}
	rank := strings.Index(bits[b:]+"1", "1") + 1 // the 1 at the end stands for the case that there is none
	out := slices.Clone(regs)
	out[i] = max(out[i], rank)
	return out
}

func Merge(x, y []int) []int {
	out := make([]int, len(x))
	for i := range x {
		out[i] = max(x[i], y[i])
	}
	return out
}

func Estimate(regs []int, alpha float64) float64 {
	m, empty, sum := float64(len(regs)), 0.0, 0.0
	for _, r := range regs {
		sum += math.Pow(2, float64(-r))
		if r == 0 {
			empty++
		}
	}
	e := alpha * m * m / sum
	if e <= 2.5*m && empty > 0 {
		e = m * math.Log(m/empty)
	}
	return math.Round(e*10) / 10
}
//== tests
Add([]int{0, 0, 0, 0}, "10001", 2)
Add([]int{0, 0, 5, 0}, "10001", 2)
Add([]int{0, 0}, "0000", 1)
Merge([]int{1, 4, 0}, []int{2, 3, 0})
Estimate([]int{1, 0, 0, 2}, 0.7)
Estimate([]int{3, 2, 4, 2}, 0.5)
Estimate([]int{4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3}, 0.673)
