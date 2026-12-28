//== starter
// quantile gives the value and true, or 0 and false if there are no values.
func quantile(q float64, bounds, counts []float64) (float64, bool) {
	// math.Round(x*10) / 10 rounds to one decimal.
	return 0, false
}

// show writes the result for the tests, and nil stands for no value.
func show(value float64, ok bool) any {
	if !ok {
		return nil
	}
	return value
}
//== solution
import "math"

// quantile gives the value and true, or 0 and false if there are no values.
func quantile(q float64, bounds, counts []float64) (float64, bool) {
	rank := q * counts[len(counts)-1]
	low, below := 0.0, 0.0
	for i, n := range counts {
		if n >= rank && n > 0 {
			value := low + (bounds[i]-low)*(rank-below)/(n-below)
			return math.Round(value*10) / 10, true
		}
		low, below = bounds[i], n
	}
	return 0, false
}

// show writes the result for the tests, and nil stands for no value.
func show(value float64, ok bool) any {
	if !ok {
		return nil
	}
	return value
}
//== tests
show(quantile(0.99, []float64{25, 50, 100, 500, 1000}, []float64{1178, 1180, 1180, 1180, 1200}))
show(quantile(0.5, []float64{100, 200}, []float64{50, 100}))
show(quantile(0.75, []float64{100, 200}, []float64{50, 100}))
show(quantile(0.5, []float64{100}, []float64{0}))
show(quantile(0.1, []float64{10, 20}, []float64{100, 100}))
