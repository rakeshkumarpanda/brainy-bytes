//== starter
const never = 1_000_000_000 // stands in crashes for a worker that never crashes

func deliveries(job, timeout int, crashes []int) int {
	// your code here
	return 0
}
//== solution
const never = 1_000_000_000 // stands in crashes for a worker that never crashes

func deliveries(job, timeout int, crashes []int) int {
	firstAck := never
	count := 0
	for count*timeout < firstAck {
		start := count * timeout
		crash := never
		if count < len(crashes) {
			crash = crashes[count]
		}
		count++
		if crash >= job && start+job < firstAck {
			firstAck = start + job
		}
	}
	return count
}
//== tests
deliveries(4, 6, []int{})
deliveries(4, 6, []int{2})
deliveries(9, 6, []int{})
deliveries(6, 6, []int{never})
deliveries(4, 6, []int{1, 3, 0})
deliveries(13, 6, []int{})
