package main

import "fmt"

func lineTotal(price, qty int) int {
	return price * qty
}

func main() {
	items := []string{"Notebook", "Pencil", "Water bottle"}
	prices := []int{45, 10, 120}
	qty := []int{3, 5, 1}

	bill := 0
	for i := 0; i < len(items); i++ {
		cost := lineTotal(prices[i], qty[i])
		fmt.Println(items[i], "x", qty[i], "=", cost)
		bill += cost
	}
	if bill > 200 {
		bill = bill - bill/10 // 10% off on big bills
	}
	fmt.Println("You pay:", bill, "rupees")
}
