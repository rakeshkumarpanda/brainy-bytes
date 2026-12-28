// 8.16 Mock interviews and the final exam
// Program "burst" in Go, from the Brainy Bytes System Design subject.
// Run it with go run burst.go.

// The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
package main

import (
	"fmt"
	"slices"
	"strconv"
)

const checked = 100 * 60 / 2 // 100 workers, 2 seconds for each file

// show puts a comma before the last three digits.
func show(n int) string {
	if n < 1000 {
		return strconv.Itoa(n)
	}
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	// 110,000 of 200,000 students come in the last hour
	arrive := slices.Concat(slices.Repeat([]int{1_000}, 50), slices.Repeat([]int{4_444}, 9), []int{20_004})

	waiting, longest, minute, all := 0, 0, 0, 0
	for minute < len(arrive) || waiting > 0 {
		if minute < len(arrive) {
			waiting += arrive[minute]
			all += arrive[minute]
		}
		waiting -= min(waiting, checked)
		longest = max(longest, waiting)
		minute++
		if minute == 50 || minute == 59 || minute == 60 {
			fmt.Printf("minute %d: %6s files wait for their check\n", minute, show(waiting))
		}
	}
	busiest := slices.Max(arrive)
	fmt.Printf("handed in: %s  busiest minute: %.0f a second\n", show(all), float64(busiest)/60)
	fmt.Println("the last check is done", minute-len(arrive), "minutes after the deadline")
	fmt.Println("workers needed to check everything at once:", (busiest*2+59)/60)
}
