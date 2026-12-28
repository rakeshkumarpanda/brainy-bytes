// 8.13 Object oriented design and patterns
// Program "factory" in Go, from the Brainy Bytes System Design subject.
// Run it with go run factory.go.

// Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only Cost.
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

type Delivery interface {
	Cost(km, grams int) int
}

type Dish struct{ price, grams int }

type Bike struct{}

func (*Bike) Cost(km, grams int) int { return 200 + 50*km }

type Van struct{ base int }

func (v *Van) Cost(km, grams int) int { return v.base + 10*km }

type Free struct{}

func (*Free) Cost(km, grams int) int { return 0 }

var makers = map[string]func() Delivery{
	"bike":     func() Delivery { return &Bike{} },
	"van":      func() Delivery { return &Van{base: 600} },
	"city-van": func() Delivery { return &Van{base: 450} },
	"free":     func() Delivery { return &Free{} },
}

func makeDelivery(name string) (Delivery, error) {
	newOne, ok := makers[name]
	if !ok {
		known := slices.Sorted(maps.Keys(makers))
		return nil, fmt.Errorf("unknown delivery '%s', known are %s", name, strings.Join(known, ", "))
	}
	return newOne(), nil
}

func checkout(basket []Dish, delivery Delivery, km int) int {
	price, grams := 0, 0
	for _, dish := range basket {
		price += dish.price
		grams += dish.grams
	}
	return price + delivery.Cost(km, grams)
}

func main() {
	basket := []Dish{{650, 500}, {250, 200}}
	for _, name := range []string{"bike", "van", "city-van", "free", "drone"} {
		way, err := makeDelivery(name)
		if err != nil {
			fmt.Println("refused:", err)
			continue
		}
		fmt.Printf("%-9s", name)
		for _, km := range []int{2, 10} {
			fmt.Printf(" %2d km %5d", km, checkout(basket, way, km))
		}
		fmt.Println()
	}
}
