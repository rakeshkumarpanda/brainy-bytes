package main

import (
	"fmt"

	"example.com/shop/cart"
)

func main() {
	c := cart.New()
	c.Add("pen", 20)
	c.Add("notebook", 55)
	fmt.Println("items:", c.Count(), "total:", c.Total())
}
