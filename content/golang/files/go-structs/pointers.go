package main

import "fmt"

type Account struct {
	Owner   string
	Balance int
}

func addBonus(a Account) {
	a.Balance += 100
}

func addBonusPtr(a *Account) {
	a.Balance += 100
}

func main() {
	x := 5
	p := &x
	*p = 7
	fmt.Println(x, p != nil)

	acc := Account{Owner: "Meera", Balance: 500}
	addBonus(acc)
	fmt.Println(acc.Balance)
	addBonusPtr(&acc)
	fmt.Println(acc.Balance)

	q := new(Account)
	q.Owner = "Kiran"
	fmt.Println(*q)
}
