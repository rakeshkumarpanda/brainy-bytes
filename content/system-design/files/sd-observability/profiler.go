// 7.1 Observability: seeing inside a running system
// Program "profiler" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/google/pprof.
// Run it with go run profiler.go.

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
