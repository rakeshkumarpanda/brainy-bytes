//@varies The random numbers are others than those of Python, so the sales and the sums differ from the text. The seed is chosen so that again four sales lie at midnight and the last one left is at minute 14,400.
// The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
package main

import (
	"fmt"
	"math/rand/v2"
)

type sale struct{ minute, cents int } // minute since the start of the month

func dayReport(sales []sale, day int) (sum int) {
	start, end := day*1440, (day+1)*1440
	for _, s := range sales {
		if start <= s.minute && s.minute <= end {
			sum += s.cents
		}
	}
	return sum
}

func monthReport(sales []sale) (sum int) {
	for _, s := range sales {
		sum += s.cents
	}
	return sum
}

func allDays(sales []sale) (sum int) {
	for day := range 30 {
		sum += dayReport(sales, day)
	}
	return sum
}

// wrong is the complaint, written as a question with yes or no.
func wrong(sales []sale) bool {
	return allDays(sales) != monthReport(sales)
}

func main() {
	random := rand.New(rand.NewPCG(500, 500))
	sales := make([]sale, 4000)
	for i := range sales {
		sales[i] = sale{random.IntN(30 * 1440), 100 + random.IntN(8900)}
	}
	fmt.Println("month:", monthReport(sales), " sum of days:", allDays(sales))

	small, looks := sales, 0
	for len(small) > 1 { // cut in half while one half still shows the fault
		half := len(small) / 2
		if wrong(small[:half]) {
			small = small[:half]
		} else {
			small = small[half:]
		}
		looks++
	}
	minute, cents := small[0].minute, small[0].cents
	day := minute / 1440
	fmt.Printf("after %d cuts one sale is left: (%d, %d)  minute %d = %d x 1440 + %d\n", looks, minute, cents, minute, day, minute%1440)
	fmt.Printf("day %d counts %d  day %d counts %d\n", day-1, dayReport(small, day-1), day, dayReport(small, day))
	midnight := 0
	for _, s := range sales {
		if s.minute%1440 == 0 {
			midnight++
		}
	}
	fmt.Println("sales at midnight in all:", midnight)
}
