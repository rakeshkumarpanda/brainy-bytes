//@note Go has a sampling profiler built in, runtime/pprof. The system interrupts the program 100 times a second, and the runtime writes down the stack. This program counts the samples itself, and go tool pprof would draw them. The function tax runs 6,000 rounds in place of 60, because compiled arithmetic is so quick that it would not appear at all.
//@varies The shares depend on the language and the computer, so they differ a little from run to run. The result is the same, about nine of ten looks find the program in the function that builds the text.
// A sampling profiler in a few lines. The runtime looks 100 times a second at what the program is doing.
package main

import (
	"bytes"
	"fmt"
	"log"
	"maps"
	"math"
	"runtime"
	"runtime/pprof"
	"slices"
	"strings"
	"time"

	"github.com/google/pprof/profile"
)

func tax(price int) int {
	sum := 0
	for i := range 6000 {
		sum += price * i % 7
	}
	return sum
}

func formatLine(item int) string {
	text := ""
	for i := range 400 {
		//@ Each round builds a new text. This is the slow habit.
		text += string(rune(65 + (item+i)%26)) // builds a text letter by letter, a slow habit
	}
	return text
}

func report(items int) int {
	total := 0
	for item := range items {
		total += tax(item) + len(formatLine(item))
	}
	return total
}

// stackOf gives our functions of one sample, the caller first.
func stackOf(sample *profile.Sample) string {
	var stack []string
	//@ Walk down to the callers, to get the whole stack.
	for _, location := range sample.Location {
		for _, line := range location.Line { // more than one if the compiler has put a function into its caller
			name := strings.TrimPrefix(line.Function.Name, "main.")
			if slices.Contains([]string{"tax", "formatLine", "report"}, name) {
				stack = append(stack, name)
			}
		}
	}
	slices.Reverse(stack)
	return strings.Join(stack, " > ")
}

func main() {
	var result bytes.Buffer
	//@ From now on the runtime looks 100 times a second.
	if err := pprof.StartCPUProfile(&result); err != nil {
		log.Fatal(err)
	}
	total := 0
	for end := time.Now().Add(2 * time.Second); time.Now().Before(end); {
		total += report(50)
	}
	pprof.StopCPUProfile()
	runtime.KeepAlive(total) // the compiler must not leave out a calculation that nobody uses
	looks, err := profile.Parse(&result)
	if err != nil {
		log.Fatal(err)
	}

	seen, samples := map[string]int64{}, int64(0)
	for _, sample := range looks.Sample {
		if stack := stackOf(sample); stack != "" {
			//@ Only counting, nothing is measured.
			seen[stack] += sample.Value[0]
			samples += sample.Value[0]
		}
	}
	fmt.Println("samples: about", math.Round(float64(samples)/100)*100)
	stacks := slices.SortedFunc(maps.Keys(seen), func(a, b string) int { return int(seen[b] - seen[a]) })
	for _, stack := range stacks {
		fmt.Printf("%4.0f%%  %s\n", 100*float64(seen[stack])/float64(samples), stack)
	}
}
