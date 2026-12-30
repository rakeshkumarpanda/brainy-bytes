// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-player.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// pair puts the two results of player into one list, so that the tests can print them.
func pair(chosen []float64, still float64) []any { return []any{chosen, still} }

func player(line, sizes []float64) (chosen []float64, still float64) {
	// your code here
	return nil, 0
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
