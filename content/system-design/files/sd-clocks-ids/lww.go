// 4.2 Time, order and unique ids
// Program "lww" in Go, from the Brainy Bytes System Design subject.
// Run it with go run lww.go.

// The later timestamp wins. Two servers, and the clock of the second one is a little behind.
package main

import (
	"fmt"
	"math/rand/v2"
	"strconv"
)

type Register struct {
	stamp int
	value string
}

func (r *Register) Write(stamp int, value string) bool {
	if stamp > r.stamp {
		r.stamp, r.value = stamp, value
		return true
	}
	return false // an older stamp: thrown away, and nobody is told
}

func main() {
	one := &Register{stamp: -1}
	fmt.Println("true time 1000, server A stamps 1000:", one.Write(1000, "Main Street"))
	fmt.Println("true time 1050, server B stamps  950:", one.Write(1050-100, "Station Road"))
	fmt.Println("the register says:", one.value)

	fmt.Println()
	fmt.Println("clock error   confirmed writes that vanished although they came later")
	for _, clockError := range []int{0, 10, 50, 100, 500} {
		random := rand.New(rand.NewPCG(2, 2))
		r, trueTime, lost := &Register{stamp: -1}, 0, 0
		for n := range 10_000 {
			trueTime += 1 + random.IntN(100) // about 50 ms between two writes of the same key
			behind := 0
			if random.Float64() < 0.5 {
				behind = clockError
			}
			if !r.Write(trueTime-behind, strconv.Itoa(n)) {
				lost++
			}
		}
		fmt.Printf("%8d ms   %5d of 10000\n", clockError, lost)
	}
}
