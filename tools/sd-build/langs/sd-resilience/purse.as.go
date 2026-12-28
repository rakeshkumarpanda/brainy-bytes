//== starter
func retries(results string, most, ratio float64) int {
	// your code here
	return -1
}
//== solution
func retries(results string, most, ratio float64) int {
	tokens, allowed := most, 0
	for _, r := range results {
		if r == 's' {
			tokens = min(most, tokens+ratio)
			continue
		}
		tokens = max(0, tokens-1)
		if tokens > most/2 {
			allowed++
		}
	}
	return allowed
}
//== tests
retries("ssfss", 10, 0.1)
retries("ffffffff", 10, 0.1)
retries("sfsfsfsf", 4, 1)
retries("ffssffssffss", 4, 0.5)
retries("", 10, 0.1)
