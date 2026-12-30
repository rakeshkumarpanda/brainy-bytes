//== starter
type Day struct{ Total, Bad int }

func budgetLeft(slo float64, days []Day) float64 {
	// your code here. math.Round(x*1000)/1000 leaves 3 decimals
	return 0
}
//== solution
import "math"

type Day struct{ Total, Bad int }

func budgetLeft(slo float64, days []Day) float64 {
	total, bad := 0, 0
	for _, day := range days {
		total += day.Total
		bad += day.Bad
	}
	if total == 0 {
		return 1
	}
	budget := (1 - slo) * float64(total)
	return math.Round((budget-float64(bad))/budget*1000) / 1000
}
//== tests
budgetLeft(0.999, []Day{{1000000, 300}, {1000000, 200}})
budgetLeft(0.999, []Day{{1000, 3}})
budgetLeft(0.99, []Day{{500, 0}, {500, 5}})
budgetLeft(0.999, []Day{})
