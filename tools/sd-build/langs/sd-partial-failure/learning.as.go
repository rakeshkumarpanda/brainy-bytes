//== starter
func SuspectAfter(gaps []float64, k, floor float64) float64 {
	// your code here
	return 0
}

func Alarms(arrivals []float64, k, floor float64, window int) []float64 {
	// your code here
	return []float64{}
}
//== solution
import "math"

func average(values []float64) float64 {
	sum := 0.0
	for _, v := range values {
		sum += v
	}
	return sum / float64(len(values))
}

func SuspectAfter(gaps []float64, k, floor float64) float64 {
	mean := average(gaps)
	squares := make([]float64, len(gaps))
	for i, g := range gaps {
		squares[i] = (g - mean) * (g - mean)
	}
	spread := math.Sqrt(average(squares))
	return math.Round(mean + k*max(spread, floor))
}

func Alarms(arrivals []float64, k, floor float64, window int) []float64 {
	gaps, found := []float64{}, []float64{}
	for i := 1; i < len(arrivals); i++ {
		gap := arrivals[i] - arrivals[i-1]
		last := gaps[max(0, len(gaps)-window):]
		if len(gaps) >= 3 && gap > SuspectAfter(last, k, floor) {
			found = append(found, arrivals[i])
		}
		gaps = append(gaps, gap)
	}
	return found
}
//== tests
SuspectAfter([]float64{1000, 1000, 1000}, 4, 50)
SuspectAfter([]float64{900, 1100, 900, 1100}, 3, 50)
SuspectAfter([]float64{500}, 2, 0)
Alarms([]float64{0, 100, 200, 300, 400, 600, 700}, 3, 10, 10)
Alarms([]float64{0, 100, 200, 300, 600, 900, 1200}, 3, 10, 3)
Alarms([]float64{0, 100, 500}, 1, 1, 5)
