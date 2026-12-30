// 7.5 Several regions and disaster recovery
// Assignment: Choose the way back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-plan.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

const noGap = -1 // stands for a log that is complete

// wayBack returns the time of the backup and the time that is reached, or nil if no backup is early enough.
func wayBack(backups []int, gap, mistake int) []int {
	target, base := mistake-1, -1
	for _, b := range backups {
		if b <= target {
			base = max(base, b)
		}
	}
	if base < 0 {
		return nil
	}
	if gap != noGap && base <= gap && gap < target {
		return []int{base, gap}
	}
	return []int{base, target}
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
	bbCheck("wayBack([]int{0, 1440}, noGap, 2000)", "[1440,1999]", func() any {
		return wayBack([]int{0, 1440}, noGap, 2000)
	})
	bbCheck("wayBack([]int{0, 1440}, 1700, 2000)", "[1440,1700]", func() any {
		return wayBack([]int{0, 1440}, 1700, 2000)
	})
	bbCheck("wayBack([]int{0, 1440}, 900, 2000)", "[1440,1999]", func() any {
		return wayBack([]int{0, 1440}, 900, 2000)
	})
	bbCheck("wayBack([]int{0, 1440}, noGap, 1440)", "[0,1439]", func() any {
		return wayBack([]int{0, 1440}, noGap, 1440)
	})
	bbCheck("wayBack([]int{500}, noGap, 300)", "null", func() any {
		return wayBack([]int{500}, noGap, 300)
	})
}
