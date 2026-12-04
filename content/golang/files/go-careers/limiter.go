package main

import (
	"fmt"
	"time"
)

type Limiter struct {
	tokens chan struct{}
}

func NewLimiter(burst int, every time.Duration) *Limiter {
	l := &Limiter{tokens: make(chan struct{}, burst)}
	for range burst {
		l.tokens <- struct{}{}
	}
	go func() {
		t := time.NewTicker(every)
		defer t.Stop()
		for range t.C {
			select {
			case l.tokens <- struct{}{}:
			default:
			}
		}
	}()
	return l
}

func (l *Limiter) Allow() bool {
	select {
	case <-l.tokens:
		return true
	default:
		return false
	}
}

func main() {
	l := NewLimiter(3, 50*time.Millisecond)
	for i := 1; i <= 5; i++ {
		fmt.Println("request", i, "allowed:", l.Allow())
	}
	time.Sleep(60 * time.Millisecond)
	fmt.Println("after a pause:", l.Allow())
}
