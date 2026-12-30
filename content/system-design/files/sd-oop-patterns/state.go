// 8.13 Object oriented design and patterns
// Program "state" in Go, from the Brainy Bytes System Design subject.
// Run it with go run state.go.

// An order that accepts a wish only in the right state. The table is the whole rule.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

var next = map[string]map[string]string{
	"new":       {"pay": "paid", "cancel": "cancelled"},
	"paid":      {"cook": "cooking", "cancel": "refunding"},
	"cooking":   {"serve": "served"},
	"refunding": {"money_back": "cancelled"},
	"served":    {},
	"cancelled": {},
}

type Order struct {
	state string
	story []string
}

func NewOrder() *Order { return &Order{state: "new", story: []string{"new"}} }

func (o *Order) Do(wish string) bool {
	after, ok := next[o.state][wish]
	if !ok {
		return false
	}
	o.state = after
	o.story = append(o.story, after)
	return true
}

func main() {
	for _, wishes := range []string{"pay cook cancel serve", "pay cancel cook money_back", "cook pay pay"} {
		order := NewOrder()
		var answers []string
		for _, wish := range strings.Fields(wishes) {
			answer := "no"
			if order.Do(wish) {
				answer = "yes"
			}
			answers = append(answers, answer)
		}
		fmt.Printf("%-28s%-16s%s\n", wishes, strings.Join(answers, " "), strings.Join(order.story, " > "))
	}
	wishes := slices.Sorted(maps.Keys(next["paid"]))
	fmt.Println("a paid order can:", "["+strings.Join(wishes, ", ")+"]")
}
