package main

import (
	"fmt"
	"strconv"
)

func grade(marks int) string {
	if marks >= 90 {
		return "A"
	} else if marks >= 75 {
		return "B"
	} else if marks >= 50 {
		return "C"
	}
	return "Try again"
}

func main() {
	fmt.Println(grade(95), grade(80), grade(55), grade(20))
	if n, err := strconv.Atoi("123"); err == nil {
		fmt.Println("number plus one:", n+1)
	} else {
		fmt.Println("not a number")
	}
}
