// 6.9 Testing distributed systems
// Program "flaky" in Go, from the Brainy Bytes System Design subject.
// Run it with go run flaky.go.

// Tests that fail now and then without a reason. How often is the whole run red although the code is right?
package main

import (
	"fmt"
	"math"
)

// red gives the chance of a red run in percent.
// flaky: chance that a healthy test fails once. tries: a test may be repeated.
func red(tests, flaky, tries float64) float64 {
	return 100 * (1 - math.Pow(1-math.Pow(flaky, tries), tests))
}

func main() {
	fmt.Println("tests    0.15% flaky   1% flaky   1% with a second try")
	names := []string{"10", "100", "1,000", "10,000"}
	for i, tests := range []float64{10, 100, 1000, 10_000} {
		fmt.Printf("%6s %11.1f%% %9.1f%% %11.1f%%\n", names[i], red(tests, 0.0015, 1), red(tests, 0.01, 1), red(tests, 0.01, 2))
	}
}
