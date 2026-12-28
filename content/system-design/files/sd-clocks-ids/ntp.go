// 4.2 Time, order and unique ids
// Program "ntp" in Go, from the Brainy Bytes System Design subject.
// Run it with go run ntp.go.

// How a computer asks for the time. The server is right, our clock is 300 ms behind.
package main

import "fmt"

const ourError = -300

// Reading holds the four readings of the clocks, all in ms.
type Reading struct {
	t1, t2, t3, t4 int
}

func ask(there, inside, back int) Reading {
	const trueTime = 10_000    // the true time when we ask
	t1 := trueTime + ourError  // our clock, when the question leaves
	t2 := trueTime + there     // clock of the server, when it arrives
	t3 := t2 + inside          // clock of the server, when the answer leaves
	t4 := t3 + back + ourError // our clock, when the answer arrives
	return Reading{t1, t2, t3, t4}
}

// Result is what the computer calculates from its four readings.
func (r Reading) Result() (travel int, offset float64) {
	travel = (r.t4 - r.t1) - (r.t3 - r.t2)
	offset = float64((r.t2-r.t1)+(r.t3-r.t4)) / 2
	return travel, offset
}

func main() {
	fmt.Println("  there  back      t1     t2     t3     t4   travel   correction   still wrong by")
	for _, way := range [][2]int{{20, 20}, {100, 100}, {20, 100}, {10, 210}} {
		there, back := way[0], way[1]
		r := ask(there, 5, back)
		travel, offset := r.Result()
		fmt.Printf("%7d%6d%8d%7d%7d%7d%9d%13.0f%17.0f ms\n", there, back, r.t1, r.t2, r.t3, r.t4, travel, offset, 300-offset)
	}

	fmt.Println()
	for _, ppm := range []float64{20, 50, 200} {
		fmt.Printf("a clock that is %3.0f millionths too fast gains %7.1f ms a day, %4.1f ms in 30 seconds\n", ppm, ppm*86400/1000, ppm*30/1000)
	}
}
