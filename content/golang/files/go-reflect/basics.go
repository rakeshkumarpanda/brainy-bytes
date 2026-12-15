package main

import (
	"fmt"
	"reflect"
)

type Rupees int

type Order struct {
	ID    int
	Items []string
}

func describe(x any) {
	t := reflect.TypeOf(x)
	v := reflect.ValueOf(x)
	fmt.Printf("%-14v kind=%-7v value=%v\n", t, t.Kind(), v)
}

func main() {
	describe(42)
	describe(Rupees(250))
	describe("chai")
	describe([]string{"tea", "bun"})
	describe(Order{ID: 7, Items: []string{"dosa"}})
	describe(&Order{ID: 8})

	v := reflect.ValueOf(Rupees(250))
	fmt.Println(v.Int()+50, v.Type().Name(), v.Kind() == reflect.Int)

	back := v.Interface().(Rupees)
	fmt.Println(back)
}
