// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "gaps" in Go, from the Brainy Bytes System Design subject.
// Run it with go run gaps.go.

package main

import "fmt"

type account struct{ rupees, waiting int }

func (a *account) spend(rupees int) string {
	free := a.rupees - a.waiting
	if free < rupees {
		return "refused"
	}
	a.rupees -= rupees
	return "allowed"
}

func moneySeenTooEarly() (string, int) {
	a := account{rupees: 100}
	a.rupees += 700        // saga 1, step 1: a refund is paid in
	second := a.spend(500) // saga 2 sees the money and spends it
	a.rupees -= 700        // saga 1 fails later and takes the refund back
	return second, a.rupees
}

func oldValueWrittenBack() int {
	a := account{rupees: 1000}
	before := a.rupees // saga 1 remembers what it found
	a.rupees -= 700    // saga 1, step 1
	a.spend(100)       // saga 2 buys something and succeeds
	a.rupees = before  // saga 1 undoes by writing the old value
	return a.rupees
}

func withAMark() (string, int) {
	a := account{rupees: 100}
	a.rupees += 700
	a.waiting += 700 // the money is there, and nobody may use it yet
	second := a.spend(500)
	a.rupees -= 700
	a.waiting -= 700
	return second, a.rupees
}

func main() {
	second, left := moneySeenTooEarly()
	fmt.Println("seen too early:     saga 2 was", second, left, "rupees left")
	fmt.Println("old value put back:", oldValueWrittenBack(), "rupees, but 1000 - 100 = 900")
	second, left = withAMark()
	fmt.Println("with a mark:        saga 2 was", second, left, "rupees left")
}
