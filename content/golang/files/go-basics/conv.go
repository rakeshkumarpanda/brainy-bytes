package main

import (
	"fmt"
	"strconv"
)

func main() {
	items := 7
	price := 12.5
	total := float64(items) * price
	fmt.Println("total:", total)
	x := 9.99
	fmt.Println("cut off:", int(x))
	s := strconv.Itoa(items) + " items"
	fmt.Println(s)
	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("forty")
	fmt.Println("error:", err)
}
