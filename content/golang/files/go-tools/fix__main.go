package main

import (
	"fmt"
	"strings"
)

func show(v interface{}) {
	fmt.Println(v)
}

func main() {
	for i := 0; i < 3; i++ {
		show(i)
	}
	parts := strings.Split("a,b,c", ",")
	for _, p := range parts {
		show(p)
	}
	m := 5
	if m > 10 {
		m = 10
	}
	show(m)
}
