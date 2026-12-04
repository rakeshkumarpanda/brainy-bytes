package main

import (
	"context"
	"fmt"
	"time"
)

func worker(ctx context.Context, out chan<- error) {
	for {
		time.Sleep(5 * time.Millisecond)
	}
}

func main() {
	out := make(chan error, 1)
	go worker(context.Background(), out)
	fmt.Println("never stops")
}
