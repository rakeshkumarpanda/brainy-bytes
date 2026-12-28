//== starter
// The tests build their slices with this: n minutes with the share a, then m minutes with the share b.
func minutes(n int, a float64, m int, b float64) []float64 {
	var all []float64
	for i := 0; i < n+m; i++ {
		if i < n {
			all = append(all, a)
		} else {
			all = append(all, b)
		}
	}
	return all
}

func rings(errors []float64, slo float64, long, short int, limit float64) bool {
	// your code here
	panic("write the function rings")
}
//== solution
// The tests build their slices with this: n minutes with the share a, then m minutes with the share b.
func minutes(n int, a float64, m int, b float64) []float64 {
	var all []float64
	for i := 0; i < n+m; i++ {
		if i < n {
			all = append(all, a)
		} else {
			all = append(all, b)
		}
	}
	return all
}

func rings(errors []float64, slo float64, long, short int, limit float64) bool {
	budget := 1 - slo
	burn := func(window int) float64 {
		sum := 0.0
		for _, share := range errors[max(0, len(errors)-window):] {
			sum += share
		}
		return sum / float64(window) / budget
	}
	return burn(long) >= limit-1e-9 && burn(short) >= limit-1e-9
}
//== tests
rings(minutes(50, 0, 10, 1), 0.999, 60, 5, 14.4)
rings(minutes(10, 1, 5, 0), 0.999, 60, 5, 14.4)
rings(minutes(30, 0.02, 0, 0), 0.999, 60, 5, 14.4)
rings(minutes(44, 0.02, 0, 0), 0.999, 60, 5, 14.4)
rings(minutes(60, 0.02, 0, 0), 0.99, 60, 5, 14.4)
