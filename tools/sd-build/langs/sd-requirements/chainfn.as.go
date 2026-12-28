//== starter
type Part struct {
	A      float64
	Copies int
}

func chain(parts []Part) float64 {
	// your code here. math.Round(x*1e6)/1e6 leaves 6 decimals
	return 0
}
//== solution
import "math"

type Part struct {
	A      float64
	Copies int
}

func chain(parts []Part) float64 {
	total := 1.0
	for _, part := range parts {
		total *= 1 - math.Pow(1-part.A, float64(part.Copies))
	}
	return math.Round(total*1e6) / 1e6
}
//== tests
chain([]Part{{0.999, 1}, {0.999, 1}, {0.999, 1}})
chain([]Part{{0.99, 2}})
chain([]Part{{0.999, 2}, {0.9, 1}})
chain([]Part{})
