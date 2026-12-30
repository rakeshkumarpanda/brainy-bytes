// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-lift.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

// Request says how many blocks the prompt and the answer need.
type Request struct{ Prompt, Answer int }

func serve(requests []Request, blocks int) []int {
	ready := make([]int, len(requests))
	running := map[int]int{} // number of the request -> blocks it holds
	next, step := 0, 0
	for next < len(requests) || len(running) > 0 {
		step++
		free := blocks - len(running) // every running request takes one more block now
		for _, held := range running {
			free -= held
		}
		for next < len(requests) && requests[next].Prompt+1 <= free {
			running[next] = requests[next].Prompt
			free -= requests[next].Prompt + 1
			next++
		}
		for i := range running {
			running[i]++
			if running[i] == requests[i].Prompt+requests[i].Answer {
				ready[i] = step
				delete(running, i)
			}
		}
	}
	return ready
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
	bbCheck("serve([]Request{{2, 1}, {2, 2}, {2, 1}}, 6)", "[1,2,3]", func() any {
		return serve([]Request{{2, 1}, {2, 2}, {2, 1}}, 6)
	})
	bbCheck("serve([]Request{{4, 2}, {4, 1}, {1, 1}}, 6)", "[2,3,4]", func() any {
		return serve([]Request{{4, 2}, {4, 1}, {1, 1}}, 6)
	})
	bbCheck("serve([]Request{{1, 1}, {1, 1}, {1, 1}}, 100)", "[1,1,1]", func() any {
		return serve([]Request{{1, 1}, {1, 1}, {1, 1}}, 100)
	})
	bbCheck("serve(nil, 5)", "[]", func() any {
		return serve(nil, 5)
	})
}
