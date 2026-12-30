//== starter
import (
	"hash/crc32"
	"slices"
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
	// your code here
	return nil
}

func owners(ring []Point, key string, copies int) []string {
	// your code here
	return nil
}
//== solution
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
//== tests
len(build(map[string]int{"a": 3, "b": 5}))
slices.IsSortedFunc(build(map[string]int{"a": 2, "b": 1}), compare)
slices.Equal(owners([]Point{{100, "a"}, {400, "b"}, {900, "c"}}, "x", 1), expected("x"))
sorted(owners(build(map[string]int{"a": 4, "b": 4, "c": 4}), "user", 3))
sorted(owners(build(map[string]int{"a": 4, "b": 4}), "user", 3))
owners([]Point{{place("k"), "here"}, {999, "last"}}, "k", 1)
