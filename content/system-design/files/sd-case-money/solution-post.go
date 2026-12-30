// 8.7 Design payments, a wallet and a stock exchange
// Assignment: A ledger that says no. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-post.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"fmt"
	"maps"
	"strings"
)

// show writes the two results of post as text, with the accounts always in the same order.
func show(now map[string]int, refused []int) string {
	var parts []string
	for _, name := range []string{"bank", "asha", "shop", "fees"} {
		if balance, ok := now[name]; ok {
			parts = append(parts, fmt.Sprintf("%s: %d", name, balance))
		}
	}
	return fmt.Sprintf("({%s}, %v)", strings.Join(parts, ", "), refused)
}

func post(accounts map[string]int, transfers []map[string]int) (now map[string]int, refused []int) {
	now, refused = maps.Clone(accounts), []int{}
	for i, lines := range transfers {
		after, sum, below := map[string]int{}, 0, false
		for name, amount := range lines {
			after[name] = now[name] + amount
			sum += amount
			below = below || after[name] < 0 && name != "bank"
		}
		if sum != 0 || below {
			refused = append(refused, i+1)
		} else {
			maps.Copy(now, after)
		}
	}
	return now, refused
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
	bbCheck("show(post(map[string]int{\"bank\": 0, \"asha\": 0}, []map[string]int{{\"bank\": -500, \"asha\": 500}}))", "\"({bank: -500, asha: 500}, [])\"", func() any {
		return show(post(map[string]int{"bank": 0, "asha": 0}, []map[string]int{{"bank": -500, "asha": 500}}))
	})
	bbCheck("show(post(map[string]int{\"asha\": 100, \"shop\": 0, \"fees\": 0}, []map[string]int{{\"asha\": -100, \"shop\": 98, \"fees\": 2}, {\"asha\": -1, \"shop\": 1}}))", "\"({asha: 0, shop: 98, fees: 2}, [2])\"", func() any {
		return show(post(map[string]int{"asha": 100, "shop": 0, "fees": 0}, []map[string]int{{"asha": -100, "shop": 98, "fees": 2}, {"asha": -1, "shop": 1}}))
	})
	bbCheck("show(post(map[string]int{\"asha\": 100, \"shop\": 0}, []map[string]int{{\"asha\": -50, \"shop\": 49}, {\"asha\": -60, \"shop\": 60}}))", "\"({asha: 40, shop: 60}, [1])\"", func() any {
		return show(post(map[string]int{"asha": 100, "shop": 0}, []map[string]int{{"asha": -50, "shop": 49}, {"asha": -60, "shop": 60}}))
	})
}
