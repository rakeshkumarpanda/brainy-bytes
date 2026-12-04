package main

import "fmt"

func main() {
	stock := map[string]int{
		"rice":  40,
		"sugar": 12,
	}
	stock["salt"] = 25
	stock["rice"] -= 5
	fmt.Println(stock["rice"], len(stock))

	n, ok := stock["tea"]
	fmt.Println(n, ok)

	delete(stock, "sugar")
	if _, ok := stock["sugar"]; !ok {
		fmt.Println("sugar is gone")
	}

	ages := make(map[string]int, 100)
	ages["Asha"] = 9
	fmt.Println(ages)
}
