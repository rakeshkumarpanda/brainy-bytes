//== starter
type counts struct{ requests, errors float64 }

func judge(canary, control counts, enough float64) string {
	// your code here
	return ""
}
//== solution
import "math"

type counts struct{ requests, errors float64 }

func judge(canary, control counts, enough float64) string {
	if canary.requests < enough {
		return "wait"
	}
	expected := canary.requests * control.errors / control.requests
	limit := max(expected+3*math.Sqrt(expected), expected+2) // both limits must be passed
	if canary.errors > limit {
		return "back"
	}
	return "go on"
}
//== tests
judge(counts{100, 9}, counts{2000, 10}, 500)
judge(counts{1800, 20}, counts{34200, 171}, 500)
judge(counts{1800, 15}, counts{34200, 171}, 500)
judge(counts{1000, 2}, counts{20000, 0}, 500)
judge(counts{1000, 3}, counts{20000, 0}, 500)
