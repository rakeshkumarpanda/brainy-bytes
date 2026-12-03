package main

import (
	"context"
	"errors"
	"fmt"
	"time"
)

func download(ctx context.Context, parts int) (int, error) {
	done := 0
	for range parts {
		select {
		case <-time.After(10 * time.Millisecond):
			done++
		case <-ctx.Done():
			return done, ctx.Err()
		}
	}
	return done, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 35*time.Millisecond)
	defer cancel()

	n, err := download(ctx, 10)
	fmt.Println("parts:", n >= 2 && n <= 4, "error:", err)
	fmt.Println(errors.Is(err, context.DeadlineExceeded))

	ctx2, cancel2 := context.WithCancel(context.Background())
	cancel2()
	_, err = download(ctx2, 10)
	fmt.Println(err)
}
