//@note Go has no function for the number of hands, so comb multiplies it out. After every step the number is whole, and it fits into an int. The function grouped writes the commas, which the package golang.org/x/text/message can do as well.
// Shuffle sharding: how many hands are there, and how much do two hands share?
package main

import (
	"fmt"
	"math"
	"strconv"
)

func comb(n, k int) int {
	hands := 1
	for i := 1; i <= k; i++ {
		hands = hands * (n - k + i) / i
	}
	return hands
}

// Chance that another random hand shares exactly k servers with mine.
func overlap(servers, hand, k int) float64 {
	return float64(comb(hand, k)) * float64(comb(servers-hand, hand-k)) / float64(comb(servers, hand))
}

func grouped(n int) string {
	text := strconv.Itoa(n)
	for i := len(text) - 3; i > 0; i -= 3 {
		text = text[:i] + "," + text[i:]
	}
	return text
}

func main() {
	for _, plan := range [][2]int{{8, 2}, {20, 4}, {100, 5}, {2048, 4}} {
		servers, hand := plan[0], plan[1]
		hands := grouped(comb(servers, hand))
		fmt.Printf("%d servers, %d for each customer: %s hands\n", servers, hand, hands)
		fmt.Print("   shares 0, 1, 2 ... with me: ")
		for k := range 3 {
			fmt.Printf("%.2f%%  ", 100*overlap(servers, hand, k))
		}
		fmt.Println("all: 1 in", hands)
	}
	const customers = 1000
	fmt.Println("one bad customer among", customers, "on 8 servers takes down with him")
	fmt.Println("   everybody on all servers:", customers-1)
	fmt.Println("   four fixed pairs        :", math.Round((customers-1)/4.0))
	fmt.Println("   hands of two            : about", math.Round((customers-1)/float64(comb(8, 2))))
}
