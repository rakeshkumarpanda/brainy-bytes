//== starter
func workers(waiting int, jobSeconds, maxWait float64, now, lowest, highest int) int {
	// your code here
	return now
}
//== solution
import "math"

func workers(waiting int, jobSeconds, maxWait float64, now, lowest, highest int) int {
	wanted := int(math.Ceil(float64(waiting) * jobSeconds / maxWait))
	if wanted < now {
		wanted = now - 1
	}
	return max(lowest, min(highest, wanted))
}
//== tests
workers(1500, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 10, 2, 50)
workers(90000, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 2, 2, 50)
workers(101, 1, 10, 3, 2, 50)
