//@note An order is a small struct and is copied as a value, so maps.Clone gives a full copy where Python needs deepcopy. A map in Go has no order, so the keys are sorted before they are printed.
// The answer got lost, so the client sends the same request a second time. What does the shop look like then?
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

type Order struct{ Cups int }

type Shop struct {
	next   int
	orders map[int]Order
}

func (s *Shop) handle(method string, order, cups int) {
	switch method {
	case "PUT": // this is how order 7 shall look
		s.orders[order] = Order{cups}
	case "DELETE": // order 7 shall not exist
		delete(s.orders, order)
	case "PATCH": // change a part, here: add to the amount
		s.orders[order] = Order{s.orders[order].Cups + cups}
	case "POST": // make a new one, the server picks the number
		s.next++
		s.orders[s.next] = Order{cups}
	}
}

func show(orders map[int]Order) string {
	var parts []string
	for _, id := range slices.Sorted(maps.Keys(orders)) {
		parts = append(parts, fmt.Sprintf("%d: {cups: %d}", id, orders[id].Cups))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func main() {
	requests := []struct {
		method string
		cups   int
	}{{"PUT", 5}, {"DELETE", 0}, {"PATCH", 1}, {"POST", 1}}
	for _, r := range requests {
		shop := &Shop{next: 7, orders: map[int]Order{7: {2}}}
		shop.handle(r.method, 7, r.cups)
		once := maps.Clone(shop.orders)
		shop.handle(r.method, 7, r.cups)
		twice := shop.orders
		verdict := "NOT the same"
		if maps.Equal(once, twice) {
			verdict = "the same"
		}
		fmt.Printf("%-6s once %s\n", r.method, show(once))
		fmt.Printf("       twice %s   %s\n", show(twice), verdict)
	}
}
