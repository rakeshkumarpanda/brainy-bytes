package main

import (
	"fmt"
	"math"
)

func main() {
	fmt.Println("int8:", math.MinInt8, "to", math.MaxInt8)
	fmt.Println("uint8:", 0, "to", math.MaxUint8)
	fmt.Println("int64 max:", math.MaxInt64)
	var small int8 = 127
	small++
	fmt.Println("127 + 1 in an int8 wraps to", small)
	fmt.Println(0.1+0.2 == 0.3, math.Abs(0.1+0.2-0.3) < 1e-9)
}
