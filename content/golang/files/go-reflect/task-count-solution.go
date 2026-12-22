package main

import (
	"fmt"
	"reflect"
)

type Profile struct {
	Name  string
	City  string
	Age   int
	Phone string
}

func empty(x any) int {
	n := 0
	for _, fv := range reflect.ValueOf(x).Fields() {
		if fv.IsZero() {
			n++
		}
	}
	return n
}

func main() {
	fmt.Println("empty:", empty(Profile{Name: "Ravi", Age: 30}))
}
