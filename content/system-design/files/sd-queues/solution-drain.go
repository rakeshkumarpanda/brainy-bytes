// 2.5 Queues and async work
// Assignment: When is the backlog gone. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-drain.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func drain(arrivals []int, capacity int) [2]int {
	waiting, largest, minutes := 0, 0, 0
	for _, arrive := range arrivals {
		waiting += arrive - capacity
		if waiting < 0 {
			waiting = 0
		}
		if waiting > largest {
			largest = waiting
		}
		if waiting > 0 {
			minutes++
		}
	}
	return [2]int{largest, minutes}
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("drain([]int{40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100)", "[300,7]", func() any {
		return drain([]int{40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100)
	})
	bbCheck("drain([]int{10, 10}, 10)", "[0,0]", func() any {
		return drain([]int{10, 10}, 10)
	})
	bbCheck("drain([]int{5, 5, 5}, 4)", "[3,3]", func() any {
		return drain([]int{5, 5, 5}, 4)
	})
	bbCheck("drain([]int{}, 5)", "[0,0]", func() any {
		return drain([]int{}, 5)
	})
	bbCheck("drain([]int{2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4)", "[15,7]", func() any {
		return drain([]int{2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4)
	})
}
