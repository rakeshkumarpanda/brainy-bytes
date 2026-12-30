// 4.2 Time, order and unique ids
// Assignment: An id maker for a clock that goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-maker.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// NoID stands in the list where no id could be made.
const NoID = -1

func MakeIDs(times []int, machine, patience int) []int {
	last, counter, out := -1, 0, []int{}
	for _, now := range times {
		if last-now > patience {
			out = append(out, NoID)
			continue
		}
		if now > last {
			last, counter = now, 0
		} else {
			counter++
			if counter == 16 {
				last, counter = last+1, 0
			}
		}
		out = append(out, last*1024+machine*16+counter)
	}
	return out
}

// show puts nil in the place of NoID, so that the tests can print it.
func show(ids []int) []any {
	out := []any{}
	for _, id := range ids {
		if id == NoID {
			out = append(out, nil)
		} else {
			out = append(out, id)
		}
	}
	return out
}

func repeat(x, n int) []int {
	out := []int{}
	for range n {
		out = append(out, x)
	}
	return out
}

func lastThree(ids []int) []int { return ids[max(0, len(ids)-3):] }

func different(ids []int) int {
	seen := map[int]bool{}
	for _, id := range ids {
		seen[id] = true
	}
	return len(seen)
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
	bbCheck("show(MakeIDs([]int{5, 5, 6}, 3, 0))", "[5168,5169,6192]", func() any {
		return show(MakeIDs([]int{5, 5, 6}, 3, 0))
	})
	bbCheck("show(MakeIDs([]int{10, 8, 10}, 0, 5))", "[10240,10241,10242]", func() any {
		return show(MakeIDs([]int{10, 8, 10}, 0, 5))
	})
	bbCheck("show(MakeIDs([]int{10, 2, 11}, 0, 5))", "[10240,null,11264]", func() any {
		return show(MakeIDs([]int{10, 2, 11}, 0, 5))
	})
	bbCheck("lastThree(MakeIDs(repeat(1, 18), 1, 1))", "[1055,2064,2065]", func() any {
		return lastThree(MakeIDs(repeat(1, 18), 1, 1))
	})
	bbCheck("different(MakeIDs(repeat(1, 100), 1, 99))", "100", func() any {
		return different(MakeIDs(repeat(1, 100), 1, 99))
	})
}
