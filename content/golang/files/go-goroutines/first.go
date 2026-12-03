package main

import (
	"fmt"
	"time"
)

func cook(dish string, minutes int) {
	time.Sleep(time.Duration(minutes) * 10 * time.Millisecond)
	fmt.Println(dish, "is ready")
}

func main() {
	go cook("rice", 3)
	go cook("curry", 2)
	cook("salad", 1)
	time.Sleep(40 * time.Millisecond)
	fmt.Println("all served")
}
