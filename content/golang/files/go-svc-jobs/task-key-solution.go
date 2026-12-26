package main

import "fmt"

type transfer struct{ id, amount int }

type bank struct {
	balance int
	next    int
	byKey   map[string]transfer
}

func (b *bank) move(key string, amount int) int {
	if old, ok := b.byKey[key]; ok {
		if old.amount != amount {
			return 0
		}
		return old.id
	}
	b.balance -= amount
	b.next++
	b.byKey[key] = transfer{b.next, amount}
	return b.next
}

func main() {
	b := &bank{balance: 100, byKey: map[string]transfer{}}
	fmt.Println(b.move("k1", 30), b.move("k1", 30), b.move("k2", 30), b.move("k1", 99), b.balance)
}
