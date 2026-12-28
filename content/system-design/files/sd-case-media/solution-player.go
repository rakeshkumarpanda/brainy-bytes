// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-player.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"math"
	"slices"
)

// pair puts the two results of player into one list, so that the tests can print them.
func pair(chosen []float64, still float64) []any { return []any{chosen, still} }

func player(line, sizes []float64) (chosen []float64, still float64) {
	buffer := 0.0
	for n, speed := range line {
		size := slices.Min(sizes)
		for _, s := range sizes {
			if n > 0 && s <= 0.8*line[n-1] {
				size = max(size, s)
			}
		}
		chosen = append(chosen, size)
		if n > 0 {
			load := 4 * size / speed
			still += max(0, load-buffer)
			buffer = max(0, buffer-load)
		}
		buffer += 4
	}
	return chosen, math.Round(still*10) / 10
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
	bbCheck("pair(player([]float64{7, 7, 1}, []float64{1, 2.5, 5}))", "[[1,5,5],14.9]", func() any {
		return pair(player([]float64{7, 7, 1}, []float64{1, 2.5, 5}))
	})
	bbCheck("pair(player([]float64{5, 5, 2, 1}, []float64{1, 2.5, 5}))", "[[1,2.5,2.5,1],0]", func() any {
		return pair(player([]float64{5, 5, 2, 1}, []float64{1, 2.5, 5}))
	})
	bbCheck("pair(player([]float64{1, 1, 1}, []float64{2, 4}))", "[[2,2,2],8]", func() any {
		return pair(player([]float64{1, 1, 1}, []float64{2, 4}))
	})
}
