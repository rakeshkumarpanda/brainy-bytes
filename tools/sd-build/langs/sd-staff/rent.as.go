//== starter
func wins(build, care, fee, growth float64, months int) int {
	// your code here
	return -1
}
//== solution
import "math"

func wins(build, care, fee, growth float64, months int) int {
	built, rented := build, 0.0
	for month := 1; month <= months; month++ {
		built += care
		rented += fee * math.Pow(1+growth/100, float64((month-1)/12))
		if built < rented {
			return month
		}
	}
	return 0
}
//== tests
wins(120000, 2000, 7000, 0, 60)
wins(162000, 4500, 4000, 50, 60)
wins(162000, 4500, 4000, 0, 60)
wins(1000, 0, 2000, 10, 12)
