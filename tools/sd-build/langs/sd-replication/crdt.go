//@note Go has no set type. A map whose values are true does the same job, and a struct with a thing and a tag can be the key.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

func merge(a, b map[string]int) map[string]int { // the larger number in each place
	all := maps.Clone(a)
	for device, n := range b {
		all[device] = max(all[device], n)
	}
	return all
}

func sum(counts map[string]int) int {
	total := 0
	for _, n := range counts {
		total += n
	}
	return total
}

// permutations returns the items in every possible order.
func permutations(items []int) [][]int {
	if len(items) == 0 {
		return [][]int{{}}
	}
	var orders [][]int
	for i, first := range items {
		others := slices.Concat(items[:i], items[i+1:])
		for _, rest := range permutations(others) {
			orders = append(orders, append([]int{first}, rest...))
		}
	}
	return orders
}

// a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
type entry struct{ thing, tag string }

type Basket struct {
	added, removed map[entry]bool
}

func NewBasket() *Basket {
	return &Basket{added: map[entry]bool{}, removed: map[entry]bool{}}
}

func (b *Basket) Add(thing, tag string) {
	b.added[entry{thing, tag}] = true
}

func (b *Basket) Remove(thing string) {
	for e := range b.added {
		if e.thing == thing {
			b.removed[e] = true
		}
	}
}

func (b *Basket) Merge(other *Basket) {
	maps.Copy(b.added, other.added)
	maps.Copy(b.removed, other.removed)
}

// Things returns the names that are left, sorted, every name once.
func (b *Basket) Things() string {
	var left []string
	for e := range b.added {
		if !b.removed[e] {
			left = append(left, e.thing)
		}
	}
	slices.Sort(left)
	return "[" + strings.Join(slices.Compact(left), ", ") + "]"
}

func main() {
	// three phones counted alone. Likes and withdrawn likes are kept apart.
	plus := []map[string]int{{"a": 5}, {"b": 2}, {"c": 4}}
	minus := []map[string]int{{"a": 1}, {}, {"c": 1}}

	results := map[int]bool{}
	for _, order := range permutations([]int{0, 1, 2, 0}) { // phone 0 even sends its state twice
		p, m := map[string]int{}, map[string]int{}
		for _, i := range order {
			p, m = merge(p, plus[i]), merge(m, minus[i])
		}
		results[sum(p)-sum(m)] = true
	}
	var all []int
	for result := range results {
		all = append(all, result)
	}
	fmt.Println("counter, all orders give:", all)

	phone, laptop := NewBasket(), NewBasket()
	phone.Add("milk", "p1")
	phone.Add("tea", "p2")
	laptop.Merge(phone)
	fmt.Printf("both see: %s\n", laptop.Things())
	phone.Remove("milk")     // on the phone, without a network
	laptop.Add("milk", "l1") // at the same time on the laptop
	laptop.Remove("tea")
	phone.Merge(laptop)
	laptop.Merge(phone)
	fmt.Printf("phone:  %s  laptop: %s\n", phone.Things(), laptop.Things())
	phone.Remove("milk")
	laptop.Merge(phone)
	fmt.Printf("after one more removal: %s  tags kept: %d added, %d removed\n", laptop.Things(), len(laptop.added), len(laptop.removed))
}
