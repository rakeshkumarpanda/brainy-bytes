package main

import "fmt"

type Account struct {
	Balance int
}

func main() {
	a := &Account{Balance: 100}
	fmt.Println(false, a.Balance)
}
