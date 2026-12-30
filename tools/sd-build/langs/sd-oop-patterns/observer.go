//@note A division by zero is a panic in Go. The bus catches it with recover, which only works in a function that was put aside with defer. That is why each call of a listener has a small function of its own.
//@varies The problem on the list is the text of the panic.

// The sale announces an event. Whoever is interested has put his name on the list.
package main

import "fmt"

type Order struct {
	Dishes, Cents, Guests int
	To                    string
}

type Listener struct {
	name   string
	action func(Order)
}

type Bus struct {
	listeners map[string][]Listener
	problems  []string
}

func (b *Bus) On(event, name string, action func(Order)) {
	b.listeners[event] = append(b.listeners[event], Listener{name, action})
}

func (b *Bus) Announce(event string, data Order) {
	for _, listener := range b.listeners[event] {
		b.tell(listener, data)
	}
}

func (b *Bus) tell(listener Listener, data Order) {
	defer func() {
		if e := recover(); e != nil {
			b.problems = append(b.problems, fmt.Sprintf("(%s, %v)", listener.name, e))
		}
	}()
	listener.action(data)
}

func stock(order Order)  { fmt.Println("  stock: minus", order.Dishes) }
func points(order Order) { fmt.Println("  points: plus", order.Cents/order.Guests) }
func mail(order Order)   { fmt.Println("  mail to", order.To) }

func main() {
	bus := &Bus{listeners: map[string][]Listener{}}
	bus.On("sold", "stock", stock)
	bus.On("sold", "points", points)
	bus.On("sold", "mail", mail)

	for _, order := range []Order{{2, 900, 2, "mira"}, {1, 650, 0, "tom"}} {
		fmt.Println("sold for", order.Cents)
		bus.Announce("sold", order)
	}
	fmt.Println("problems to look at:", bus.problems)
}
