//== starter
// crossing also says whether there is such a number. Go has no default values, so the tests always pass minimum.
func crossing(costPerMillion, containerMonth, atOnce, seconds float64, minimum int) (rate int, found bool) {
	// your code here
	return 0, false
}

// orNil makes one value of the two results, so that a test can compare it.
func orNil(rate int, found bool) any {
	if !found {
		return nil
	}
	return rate
}
//== solution
import "math"

// crossing also says whether there is such a number. Go has no default values, so the tests always pass minimum.
func crossing(costPerMillion, containerMonth, atOnce, seconds float64, minimum int) (rate int, found bool) {
	for rate := 1; rate <= 10_000; rate++ {
		function := float64(rate) * 3600 * 730 / 1e6 * costPerMillion
		count := max(minimum, int(math.Ceil(float64(rate)*seconds/atOnce)))
		if float64(count)*containerMonth < function {
			return rate, true
		}
	}
	return 0, false
}

// orNil makes one value of the two results, so that a test can compare it.
func orNil(rate int, found bool) any {
	if !found {
		return nil
	}
	return rate
}
//== tests
orNil(crossing(1.87, 36.04, 20, 0.1, 2))
orNil(crossing(16.87, 36.04, 20, 1.0, 2))
orNil(crossing(1.87, 36.04, 20, 0.1, 6))
orNil(crossing(0.10, 36.04, 1, 0.1, 2))
