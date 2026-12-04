package main

import "fmt"

func safeDivide(a, b int) (q int, err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("recovered: %v", r)
		}
	}()
	q = a / b
	return
}

func main() {
	defer fmt.Println("3: deferred first, runs last")
	defer fmt.Println("2: deferred second")
	x := 1
	defer fmt.Println("1: x was", x)
	x = 99
	fmt.Println(safeDivide(10, 2))
	fmt.Println(safeDivide(1, 0))
	fmt.Println("main body ends, x is", x)
}
