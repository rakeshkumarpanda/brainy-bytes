package main

import "fmt"

var total = price * qty

var price = load("price", 40)
var qty = load("qty", 3)

func load(name string, v int) int {
	fmt.Println("set", name, "=", v)
	return v
}

func init() {
	fmt.Println("init runs, total is", total)
}

func main() {
	fmt.Println("main runs")
}
