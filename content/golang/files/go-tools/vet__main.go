package main

import (
	"context"
	"fmt"
	"sync"
	"time"
)

type Counter struct {
	mu sync.Mutex
	n  int
}

func show(c Counter) {
	fmt.Println(c.n)
}

func greet() {
	fmt.Println("hello")
	return
	fmt.Println("never runs")
}

func main() {
	fmt.Printf("total %d rupees\n", "120")
	var c Counter
	show(c)
	ctx, _ := context.WithTimeout(context.Background(), time.Second)
	_ = ctx
	greet()
}
