// 6.9 Testing distributed systems
// Assignment: Make the finding small. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-shrink.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func shrink(numbers []int, fails func(list []int) bool) []int {
	now, i := numbers, 0
	for i < len(now) {
		shorter := append([]int{}, now[:i]...)
		shorter = append(shorter, now[i+1:]...)
		if fails(shorter) {
			now = shorter
		} else {
			i++
		}
	}
	return now
}

func hasTwins(list []int) bool {
	seen := map[int]bool{}
	for _, x := range list {
		if seen[x] {
			return true
		}
		seen[x] = true
	}
	return false
}

func hasLarge(list []int) bool {
	for _, x := range list {
		if x > 20 {
			return true
		}
	}
	return false
}

func sumIs11(list []int) bool {
	sum := 0
	for _, x := range list {
		sum += x
	}
	return sum == 11
}

func always(list []int) bool {
	return true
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
	bbCheck("shrink([]int{17, 4, 23, 9, 4, 12}, hasTwins)", "[4,4]", func() any {
		return shrink([]int{17, 4, 23, 9, 4, 12}, hasTwins)
	})
	bbCheck("shrink([]int{1, 30, 2, 40}, hasLarge)", "[40]", func() any {
		return shrink([]int{1, 30, 2, 40}, hasLarge)
	})
	bbCheck("shrink([]int{5, 6}, sumIs11)", "[5,6]", func() any {
		return shrink([]int{5, 6}, sumIs11)
	})
	bbCheck("shrink([]int{1, 2, 3}, always)", "[]", func() any {
		return shrink([]int{1, 2, 3}, always)
	})
}
