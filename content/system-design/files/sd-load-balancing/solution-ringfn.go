// 2.1 Load balancers, proxies and gateways
// Assignment: Find the server on the ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ringfn.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "sort"

type Point struct {
	At     int
	Server string
}

func owner(ring []Point, position int) *string {
	if len(ring) == 0 {
		return nil
	}
	sort.Slice(ring, func(i, j int) bool { return ring[i].At < ring[j].At })
	// the first point that is equal or larger, or len(ring) if there is none
	i := sort.Search(len(ring), func(i int) bool { return ring[i].At >= position })
	return &ring[i%len(ring)].Server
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
	bbCheck("owner([]Point{{50, \"A\"}, {150, \"B\"}, {300, \"C\"}}, 60)", "\"B\"", func() any {
		return owner([]Point{{50, "A"}, {150, "B"}, {300, "C"}}, 60)
	})
	bbCheck("owner([]Point{{300, \"C\"}, {50, \"A\"}, {150, \"B\"}}, 150)", "\"B\"", func() any {
		return owner([]Point{{300, "C"}, {50, "A"}, {150, "B"}}, 150)
	})
	bbCheck("owner([]Point{{50, \"A\"}, {150, \"B\"}, {300, \"C\"}}, 310)", "\"A\"", func() any {
		return owner([]Point{{50, "A"}, {150, "B"}, {300, "C"}}, 310)
	})
	bbCheck("owner([]Point{}, 5)", "null", func() any {
		return owner([]Point{}, 5)
	})
}
