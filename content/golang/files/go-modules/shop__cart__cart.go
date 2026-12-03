package cart

import "example.com/shop/internal/tax"

type Cart struct {
	items map[string]int
}

func New() *Cart {
	return &Cart{items: map[string]int{}}
}

func (c *Cart) Add(name string, price int) {
	c.items[name] += price
}

func (c *Cart) Count() int {
	return len(c.items)
}

func (c *Cart) Total() int {
	sum := 0
	for _, p := range c.items {
		sum += p
	}
	return sum + tax.On(sum)
}
