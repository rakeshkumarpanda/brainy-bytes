package main

import (
	"fmt"
	"time"
)

func main() {
	start := time.Now()
	time.Sleep(20 * time.Millisecond)
	took := time.Since(start)
	fmt.Println("slept at least 20ms:", took >= 20*time.Millisecond)

	tk := time.NewTicker(10 * time.Millisecond)
	defer tk.Stop()
	timeout := time.After(55 * time.Millisecond)
	ticks := 0
	for {
		select {
		case <-tk.C:
			ticks++
		case <-timeout:
			fmt.Println("ticks:", ticks >= 4 && ticks <= 5)
			return
		}
	}
}
