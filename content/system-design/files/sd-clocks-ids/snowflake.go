// 4.2 Time, order and unique ids
// Program "snowflake" in Go, from the Brainy Bytes System Design subject.
// Run it with go run snowflake.go.

// A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
package main

import (
	"errors"
	"fmt"
)

const epoch = 1_700_000_000_000 // our own year zero, in milliseconds

type Maker struct {
	machine, last, n int64
}

func (m *Maker) Make(now int64) (int64, error) {
	if now < m.last {
		return 0, fmt.Errorf("the clock went back by %d ms, no id", m.last-now)
	}
	if now == m.last {
		m.n++
		if m.n == 4096 {
			return 0, errors.New("4096 ids in one millisecond, wait for the next")
		}
	} else {
		m.last, m.n = now, 0
	}
	return (now-epoch)<<22 | m.machine<<12 | m.n, nil
}

func read(id int64) string {
	return fmt.Sprintf("time %d, machine %d, counter %d", id>>22, id>>12&1023, id&4095)
}

func main() {
	m := &Maker{machine: 7, last: -1}
	t := int64(epoch + 5)
	for _, now := range []int64{t, t, t + 1} {
		x, err := m.Make(now)
		if err != nil {
			panic(err)
		}
		fmt.Printf("%12d  = %s\n", x, read(x))
	}
	second := &Maker{machine: 8, last: -1}
	other, err := second.Make(t + 1)
	if err != nil {
		panic(err)
	}
	fmt.Printf("%12d  = %s   from machine 8\n", other, read(other))
	if _, err := m.Make(t - 20); err != nil {
		fmt.Println("refused:", err)
	}
	fmt.Printf("years until 41 bits are used up: %.1f\n", float64(1<<41)/1000/86400/365.25)
	fmt.Println("ids per second from one machine, at most:", 4096*1000)
}
