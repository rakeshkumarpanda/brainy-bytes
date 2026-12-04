package main

import (
	"context"
	"fmt"
	"time"
)

func worker(ctx context.Context, out chan<- error) {
	for {
		select {
		case <-ctx.Done():
			out <- ctx.Err()
			return
		case <-time.After(5 * time.Millisecond):
		}
	}
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	out := make(chan error, 1)
	go worker(ctx, out)
	time.Sleep(22 * time.Millisecond)
	cancel()
	fmt.Println(<-out)
}
