package main

import "fmt"

type Account struct {
	Balance int
}

func (a *Account) Withdraw(n int) bool {
	if n > a.Balance {
		return false
	}
	a.Balance -= n
	return true
}

func main() {
	a := &Account{Balance: 100}
	ok := a.Withdraw(70)
	fmt.Println(ok, a.Balance)
	ok = a.Withdraw(50)
	fmt.Println(ok, a.Balance)
}
