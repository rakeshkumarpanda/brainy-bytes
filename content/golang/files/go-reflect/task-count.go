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
	_ = reflect.ValueOf(x)
	return 0
}

func main() {
	fmt.Println("empty:", empty(Profile{Name: "Ravi", Age: 30}))
}
