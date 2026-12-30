//== starter
const noGap = -1 // stands for a log that is complete

// wayBack returns the time of the backup and the time that is reached, or nil if no backup is early enough.
func wayBack(backups []int, gap, mistake int) []int {
	// your code here
	return []int{-1, -1}
}
//== solution
const noGap = -1 // stands for a log that is complete

// wayBack returns the time of the backup and the time that is reached, or nil if no backup is early enough.
func wayBack(backups []int, gap, mistake int) []int {
	target, base := mistake-1, -1
	for _, b := range backups {
		if b <= target {
			base = max(base, b)
		}
	}
	if base < 0 {
		return nil
	}
	if gap != noGap && base <= gap && gap < target {
		return []int{base, gap}
	}
	return []int{base, target}
}
//== tests
wayBack([]int{0, 1440}, noGap, 2000)
wayBack([]int{0, 1440}, 1700, 2000)
wayBack([]int{0, 1440}, 900, 2000)
wayBack([]int{0, 1440}, noGap, 1440)
wayBack([]int{500}, noGap, 300)
