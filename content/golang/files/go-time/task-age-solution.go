package main

import (
	"fmt"
	"time"
)

func main() {
	from, _ := time.Parse(time.DateOnly, "2026-12-03")
	to, _ := time.Parse(time.DateOnly, "2027-01-17")
	days := int(to.Sub(from).Hours() / 24)
	fmt.Println("days:", days)
}
