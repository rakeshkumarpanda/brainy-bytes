//@note The package regexp of Go is one of the engines that never go back. Its work grows evenly with the text, so a Go program does not have this problem with its own patterns. The matcher here is written by hand to show how the other kind works.
// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
package main

import (
	"fmt"
	"strings"
)

func steps(pattern, text string) int {
	count := 0

	var match func(p, t int) bool
	match = func(p, t int) bool { // does the pattern from p on fit the text from t on
		//@ Every attempt to continue counts as one step.
		count++
		if p == len(pattern) {
			return true
		}
		if pattern[p] == '*' { // a star takes as much as it can, then gives back
			//@ A star tries the longest piece first and then shorter ones. This is backtracking.
			for end := len(text); end >= t; end-- {
				if match(p+1, end) {
					return true
				}
			}
			return false
		}
		return t < len(text) && text[t] == pattern[p] && match(p+1, t+1)
	}

	//@ And all of it again from each place in the text.
	for start := 0; start <= len(text); start++ { // try every place in the text
		if match(0, start) {
			break
		}
	}
	return count
}

// thousands writes 95283 as 95,283.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	fmt.Println("length   steps when = is there   steps when it is missing")
	for _, n := range []int{10, 20, 40, 80} {
		there := steps("**=*", "x="+strings.Repeat("x", n-2))
		missing := steps("**=*", strings.Repeat("x", n))
		fmt.Printf("%6d   %21s   %24s\n", n, thousands(there), thousands(missing))
	}
	letters := strings.Repeat("x", 80)
	//@ The same meaning with one star less.
	fmt.Println("one star, 80 letters, no = in the text:", thousands(steps("*=*", letters)), "steps")
	fmt.Println("'=' in text, 80 letters:", strings.Contains(letters, "="), "after at most 80 looks")
}
