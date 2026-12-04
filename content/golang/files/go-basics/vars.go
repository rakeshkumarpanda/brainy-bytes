package main

import "fmt"

var appName = "Brainy Bytes"

func main() {
	var age int = 12
	var price float64
	city := "Pune"
	a, b := 3, 4
	a, b = b, a
	fmt.Println(appName, age, price, city)
	fmt.Println("swapped:", a, b)
	fmt.Printf("%T %T %T\n", age, price, city)
}
