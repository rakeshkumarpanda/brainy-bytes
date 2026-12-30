// 8.7 Design payments, a wallet and a stock exchange
// Assignment: Eat through the order book. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-buy.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type offer struct{ price, number, shares int }

// trade holds the number, the shares and the price, in this order.
type trade [3]int

func buy(sells []offer, shares, limit int) []trade {
	// your code here
	return []trade{}
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("buy([]offer{{102, 1, 5}, {101, 2, 3}, {101, 3, 4}}, 5, 101)", "[[2,3,101],[3,2,101]]", func() any {
		return buy([]offer{{102, 1, 5}, {101, 2, 3}, {101, 3, 4}}, 5, 101)
	})
	bbCheck("buy([]offer{{103, 1, 4}, {101, 2, 3}, {102, 3, 5}}, 10, 103)", "[[2,3,101],[3,5,102],[1,2,103]]", func() any {
		return buy([]offer{{103, 1, 4}, {101, 2, 3}, {102, 3, 5}}, 10, 103)
	})
	bbCheck("buy([]offer{{105, 1, 5}, {104, 2, 2}}, 6, 100)", "[]", func() any {
		return buy([]offer{{105, 1, 5}, {104, 2, 2}}, 6, 100)
	})
}
