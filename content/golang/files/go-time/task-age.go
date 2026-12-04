package main

import (
	"fmt"
	"time"
)

func main() {
	from := "2026-12-03"
	to := "2027-01-17"
	_ = time.DateOnly
	fmt.Println("days:", from, to)
}
