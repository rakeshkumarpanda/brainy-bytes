//== starter
func peakQPS(dau, actionsEach int, peakFactor float64) int {
	// your code here
	return 0
}
//== solution
import "math"

func peakQPS(dau, actionsEach int, peakFactor float64) int {
	perDay := dau * actionsEach
	return int(math.Round(float64(perDay) / 86_400 * peakFactor))
}
//== tests
peakQPS(50_000_000, 2, 3)
peakQPS(86_400, 1, 1)
peakQPS(1_000_000, 10, 2)
peakQPS(200_000_000, 40, 3)
