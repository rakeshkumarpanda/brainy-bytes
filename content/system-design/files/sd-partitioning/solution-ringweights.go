// 3.6 Partitioning and sharding
// Assignment: A hash ring with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-ringweights.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"fmt"
	"hash/crc32"
	"slices"
	"sort"
	"strings"
)

type Point struct {
	Place   int
	Machine string
}

func place(text string) int { return int(crc32.ChecksumIEEE([]byte(text)) % 1000) }

// The tests use compare to look at the order of the ring, and sorted to print the machines in order.
func compare(a, b Point) int {
	if a.Place != b.Place {
		return a.Place - b.Place
	}
	return strings.Compare(a.Machine, b.Machine)
}

// expected says where the walk from the key must end if a, b and c stand at 100, 400 and 900.
func expected(key string) []string {
	p := place(key)
	if p <= 100 || p > 900 {
		return []string{"a"}
	} else if p <= 400 {
		return []string{"b"}
	}
	return []string{"c"}
}

func sorted(names []string) []string {
	slices.Sort(names)
	return names
}

func build(weights map[string]int) []Point {
	var ring []Point
	for machine, n := range weights {
		for i := range n {
			ring = append(ring, Point{place(fmt.Sprintf("%s-%d", machine, i)), machine})
		}
	}
	slices.SortFunc(ring, compare)
	return ring
}

func owners(ring []Point, key string, copies int) []string {
	start := sort.Search(len(ring), func(i int) bool { return ring[i].Place >= place(key) })
	var found []string
	for step := 0; step < len(ring) && len(found) < copies; step++ {
		machine := ring[(start+step)%len(ring)].Machine // the remainder jumps over the top
		if !slices.Contains(found, machine) {
			found = append(found, machine)
		}
	}
	return found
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
	bbCheck("len(build(map[string]int{\"a\": 3, \"b\": 5}))", "8", func() any {
		return len(build(map[string]int{"a": 3, "b": 5}))
	})
	bbCheck("slices.IsSortedFunc(build(map[string]int{\"a\": 2, \"b\": 1}), compare)", "true", func() any {
		return slices.IsSortedFunc(build(map[string]int{"a": 2, "b": 1}), compare)
	})
	bbCheck("slices.Equal(owners([]Point{{100, \"a\"}, {400, \"b\"}, {900, \"c\"}}, \"x\", 1), expected(\"x\"))", "true", func() any {
		return slices.Equal(owners([]Point{{100, "a"}, {400, "b"}, {900, "c"}}, "x", 1), expected("x"))
	})
	bbCheck("sorted(owners(build(map[string]int{\"a\": 4, \"b\": 4, \"c\": 4}), \"user\", 3))", "[\"a\",\"b\",\"c\"]", func() any {
		return sorted(owners(build(map[string]int{"a": 4, "b": 4, "c": 4}), "user", 3))
	})
	bbCheck("sorted(owners(build(map[string]int{\"a\": 4, \"b\": 4}), \"user\", 3))", "[\"a\",\"b\"]", func() any {
		return sorted(owners(build(map[string]int{"a": 4, "b": 4}), "user", 3))
	})
	bbCheck("owners([]Point{{place(\"k\"), \"here\"}, {999, \"last\"}}, \"k\", 1)", "[\"here\"]", func() any {
		return owners([]Point{{place("k"), "here"}, {999, "last"}}, "k", 1)
	})
}
