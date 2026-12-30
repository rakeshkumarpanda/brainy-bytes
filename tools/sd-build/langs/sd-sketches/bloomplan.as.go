//== starter
// Plan returns the number of bits and the number of hash functions.
func Plan(keys int, share float64) [2]int {
	// your code here
	return [2]int{0, 0}
}

func Alarms(m, k, keys int) float64 {
	// your code here
	return 0
}

func TooFull(m, k, keys int, limit float64) int {
	// your code here
	return 0
}
//== solution
import "math"

// Plan returns the number of bits and the number of hash functions.
func Plan(keys int, share float64) [2]int {
	m := math.Ceil(-float64(keys) * math.Log(share) / (math.Ln2 * math.Ln2))
	return [2]int{int(m), max(1, int(math.Round(m/float64(keys)*math.Ln2)))}
}

func Alarms(m, k, keys int) float64 {
	share := math.Pow(1-math.Exp(-float64(k*keys)/float64(m)), float64(k))
	return math.Round(share*10_000) / 10_000
}

func TooFull(m, k, keys int, limit float64) int {
	n := keys
	for Alarms(m, k, n) <= limit {
		n += keys
	}
	return n
}
//== tests
Plan(1000, 0.01)
Plan(1000, 0.9)[1]
Alarms(10000, 7, 1000)
Alarms(16, 2, 3)
TooFull(9586, 7, 1000, 0.1)
TooFull(9586, 7, 1000, 0.5)
