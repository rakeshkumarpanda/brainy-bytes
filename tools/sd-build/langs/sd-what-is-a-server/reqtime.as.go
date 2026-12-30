//== starter
func requestTime(rtt float64, dnsCached, reuse, cacheHit bool) float64 {
	// your code here
	return 0
}
//== solution
func requestTime(rtt float64, dnsCached, reuse, cacheHit bool) float64 {
	total := 0.0
	if !dnsCached {
		total += rtt + 20
	}
	if !reuse {
		total += 2 * rtt
	}
	total += rtt/2 + 6 + 1
	if !cacheHit {
		total += 10
	}
	total += rtt / 2
	return total
}
//== tests
requestTime(40, false, false, false)
requestTime(40, true, true, true)
requestTime(100, true, false, true)
requestTime(10, false, true, false)
