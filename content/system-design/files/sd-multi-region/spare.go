// 7.5 Several regions and disaster recovery
// Program "spare" in Go, from the Brainy Bytes System Design subject.
// Run it with go run spare.go.

// How full may each region be, so that the others can carry its customers when it is gone?
package main

import "fmt"

func main() {
	total := 900.0 // requests per second of the whole shop, in hundreds

	fmt.Println("regions   load each   room each needs   bought in all   idle on a normal day")
	for _, n := range []float64{2, 3, 4, 6} {
		normal := total / n
		needed := total / (n - 1) // one region is gone, the rest shares everything
		bought := needed * n
		fmt.Printf("%4.0f      %7.0f      %9.0f       %9.0f          %7.0f%%\n",
			n, normal, needed, bought, 100*(1-total/bought))
	}
}
