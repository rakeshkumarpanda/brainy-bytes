package main

import (
	"errors"
	"fmt"
)

func divide(a, b int) (int, error) {
	if b == 0 {
		return 0, errors.New("cannot divide by zero")
	}
	return a / b, nil
}

func split(total int) (rupees, paise int) {
	rupees = total / 100
	paise = total % 100
	return
}

func main() {
	q, err := divide(10, 2)
	fmt.Println(q, err)
	if _, err := divide(1, 0); err != nil {
		fmt.Println("error:", err)
	}
	r, p := split(1999)
	fmt.Println(r, "rupees and", p, "paise")
}
