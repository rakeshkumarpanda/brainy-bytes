//== starter
// The result is a number, or nil when the queue never gets empty.
func drain(burstRate, burstSeconds, normalRate, workerRate int) any {
	// your code here
	return -1.0
}
//== solution
import "math"

// The result is a number, or nil when the queue never gets empty.
func drain(burstRate, burstSeconds, normalRate, workerRate int) any {
	backlog := max(0, (burstRate-workerRate)*burstSeconds)
	if backlog == 0 {
		return 0.0
	}
	spare := workerRate - normalRate // what is left to empty the queue
	if spare <= 0 {
		return nil
	}
	return math.Round(10*float64(backlog)/float64(spare)) / 10
}
//== tests
drain(20000, 60, 4000, 6000)
drain(20000, 60, 4000, 4000)
drain(3000, 60, 1000, 5000)
drain(20000, 60, 4000, 10000)
