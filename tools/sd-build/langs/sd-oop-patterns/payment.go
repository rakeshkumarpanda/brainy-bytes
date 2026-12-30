package main

import (
	"fmt"
	"strings"
)

// Payment is the promise: take the money and return true, or change nothing and return false.
//@ An interface lists methods without a body.
type Payment interface {
	Pay(cents int) bool
}

type LunchCard struct {
	//@ A small first letter means private. Other packages cannot reach this field.
	cents int
}

//@ With this method a *LunchCard keeps the promise. Nothing else has to be declared.
func (c *LunchCard) Pay(cents int) bool {
	if cents > c.cents {
		return false
	}
	c.cents -= cents
	return true
}

type Voucher struct {
	used bool
}

func (v *Voucher) Pay(cents int) bool {
	if v.used || cents > 700 {
		return false
	}
	v.used = true
	return true
}

func buy(name string, cents int, ways []Payment) string {
	for _, way := range ways {
		//@ buy never asks which kind it has. It only calls Pay.
		if way.Pay(cents) {
			kind := strings.TrimPrefix(fmt.Sprintf("%T", way), "*main.")
			return name + ": paid with " + kind
		}
	}
	return name + ": please pay in cash"
}

func main() {
	ways := []Payment{&Voucher{}, &LunchCard{cents: 1000}}
	fmt.Println(buy("soup", 450, ways))
	fmt.Println(buy("fish", 650, ways))
	fmt.Println(buy("rice", 500, ways))
}
