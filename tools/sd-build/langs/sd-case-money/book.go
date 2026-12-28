//@note The package container/heap works on any type that has the five methods below. They say how to compare, swap, add and remove, and the package does the rest.
// A small stock exchange: best price first, and at the same price whoever came first.
package main

import (
	"cmp"
	"container/heap"
	"fmt"
	"log"
	"strings"
)

type offer struct {
	key, number int
	who         string
	shares      int
}

// side is a heap, the best offer is always on top, at place 0.
type side []offer

func (s side) Len() int      { return len(s) }
func (s side) Swap(i, j int) { s[i], s[j] = s[j], s[i] }
func (s *side) Push(x any)   { *s = append(*s, x.(offer)) }
func (s side) Less(i, j int) bool {
	return cmp.Or(cmp.Compare(s[i].key, s[j].key), cmp.Compare(s[i].number, s[j].number)) < 0
}
func (s *side) Pop() any {
	last := len(*s) - 1
	x := (*s)[last]
	*s = (*s)[:last]
	return x
}

func (s side) String() string {
	rest := append(side{}, s...)
	var parts []string
	for rest.Len() > 0 {
		o := heap.Pop(&rest).(offer)
		parts = append(parts, fmt.Sprintf("(%s, %d, %d)", o.who, max(o.key, -o.key), o.shares))
	}
	return "[" + strings.Join(parts, ", ") + "]"
}

var (
	buys, sells side
	number      int
)

func order(kind, who string, price, shares int) {
	number++ // the place in the line
	mine, other, key := &sells, &buys, price
	if kind == "buy" {
		mine, other, key = &buys, &sells, -price
	}
	for shares > 0 && other.Len() > 0 {
		top := &(*other)[0]
		best := max(top.key, -top.key)
		if kind == "buy" && price < best || kind == "sell" && price > best {
			break // the prices do not meet
		}
		n := min(shares, top.shares)
		fmt.Printf("   trade: %d shares at %d between %s and %s\n", n, best, who, top.who)
		shares -= n
		top.shares -= n
		if top.shares == 0 {
			heap.Pop(other)
		}
	}
	if shares > 0 {
		heap.Push(mine, offer{key, number, who, shares})
	}
}

func main() {
	for _, line := range []string{"sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30"} {
		var kind, who string
		var price, shares int
		if _, err := fmt.Sscan(line, &kind, &who, &price, &shares); err != nil {
			log.Fatal(err)
		}
		fmt.Println(line)
		order(kind, who, price, shares)
	}
	fmt.Println("left to buy: ", buys)
	fmt.Println("left to sell:", sells)
}
