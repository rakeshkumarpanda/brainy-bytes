// 8.13 Object oriented design and patterns
// Program "props" in Go, from the Brainy Bytes System Design subject.
// Run it with go run props.go.

// A list that counts how many dishes were ever added. First by embedding, then by composition.
package main

import "fmt"

// Dishes is an ordinary list with three methods.
type Dishes []string

func (d *Dishes) Add(dish string) { *d = append(*d, dish) }
func (d *Dishes) AddAll(more ...string) {
	for _, dish := range more {
		d.Add(dish)
	}
}
func (d *Dishes) Clear() { *d = nil }

type CountingList struct {
	Dishes
	added int
}

func (c *CountingList) Add(dish string) {
	c.added++
	c.Dishes.Add(dish)
}

type Menu struct {
	dishes Dishes
	added  int
}

func (m *Menu) Add(dish string) {
	m.added++
	m.dishes.Add(dish)
}

func (m *Menu) AddAll(more ...string) {
	for _, dish := range more {
		m.Add(dish)
	}
}

func (m *Menu) Len() int { return len(m.dishes) }

type clearer interface{ Clear() }

func canClear(menu any) bool {
	_, ok := menu.(clearer)
	return ok
}

func main() {
	a := &CountingList{}
	a.Add("soup")
	a.AddAll("rice", "fish")
	a.Dishes = append(a.Dishes, "cake")
	fmt.Println("inheritance: holds", len(a.Dishes), "and counted", a.added)

	b := &Menu{}
	b.Add("soup")
	b.AddAll("rice", "fish", "cake")
	fmt.Println("composition: holds", b.Len(), "and counted", b.added)
	fmt.Println("can somebody clear it:", canClear(a), canClear(b))
}
