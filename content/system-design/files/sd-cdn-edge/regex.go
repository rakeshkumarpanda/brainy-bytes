// 2.3 CDNs and the edge
// Program "regex" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run regex.go.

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
		count++
		if p == len(pattern) {
			return true
		}
		if pattern[p] == '*' { // a star takes as much as it can, then gives back
			for end := len(text); end >= t; end-- {
				if match(p+1, end) {
					return true
				}
			}
			return false
		}
		return t < len(text) && text[t] == pattern[p] && match(p+1, t+1)
	}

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
	fmt.Println("one star, 80 letters, no = in the text:", thousands(steps("*=*", letters)), "steps")
	fmt.Println("'=' in text, 80 letters:", strings.Contains(letters, "="), "after at most 80 looks")
}
