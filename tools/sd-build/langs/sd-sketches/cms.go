//@note The hash of 64 bits is a few lines of its own, so the program needs no package. Random numbers with weights are made with the sums of all weights and sort.SearchFloat64s.
//@varies The hash function and the random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
	"sort"
)

const seed = 1

// hash makes 64 bits of a text: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function.
func hash(text string) uint64 {
	h := uint64(0xcbf29ce484222325) ^ seed
	for i := range len(text) {
		h = (h ^ uint64(text[i])) * 0x100000001b3
	}
	h = (h ^ h>>33) * 0xff51afd7ed558ccd
	h = (h ^ h>>33) * 0xc4ceb9fe1a85ec53
	return h ^ h>>33
}

type CountMin struct {
	w    uint64
	rows [][]int
}

func NewCountMin(share, chance float64) *CountMin {
	w, d := int(math.Ceil(math.E/share)), int(math.Ceil(math.Log(1/chance)))
	c := &CountMin{w: uint64(w), rows: make([][]int, d)}
	for i := range c.rows {
		c.rows[i] = make([]int, w)
	}
	return c
}

func (c *CountMin) places(key string) []uint64 {
	h := hash(key)
	a, b := h>>32, h&0xffffffff|1
	places := make([]uint64, len(c.rows))
	for i := range places {
		places[i] = (a + uint64(i)*b) % c.w
	}
	return places
}

// Add counts the key and returns the new estimate.
func (c *CountMin) Add(key string) int {
	for i, p := range c.places(key) {
		c.rows[i][p]++
	}
	return c.Count(key)
}

func (c *CountMin) Count(key string) int {
	estimate := math.MaxInt
	for i, p := range c.places(key) {
		estimate = min(estimate, c.rows[i][p])
	}
	return estimate
}

// largest returns the names with the largest counts.
func largest(counts map[string]int, n int) []string {
	names := make([]string, 0, len(counts))
	for name := range counts {
		names = append(names, name)
	}
	sort.Slice(names, func(i, j int) bool { return counts[names[i]] > counts[names[j]] })
	return names[:n]
}

func comma(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	// 200,000 views of 50,000 videos. Video number i is chosen with the weight 1 / (i + 1).
	random := rand.New(rand.NewPCG(1, 1))
	sums := make([]float64, 50_000) // the sum of all weights up to each video
	sum := 0.0
	for i := range sums {
		sum += 1 / float64(i+1)
		sums[i] = sum
	}

	sketch, truth, top := NewCountMin(0.001, 0.01), map[string]int{}, map[string]int{}
	var order []string // the videos in the order in which they were seen first
	for range 200_000 {
		key := fmt.Sprintf("video%d", sort.SearchFloat64s(sums, random.Float64()*sum))
		if truth[key] == 0 {
			order = append(order, key)
		}
		truth[key]++
		n := sketch.Add(key)
		if _, known := top[key]; known || len(top) < 10 {
			top[key] = n
			continue
		}
		smallest := ""
		for name, count := range top {
			if smallest == "" || count < top[smallest] {
				smallest = name
			}
		}
		if n > top[smallest] { // push out the smallest of the ten
			delete(top, smallest)
			top[key] = n
		}
	}

	d := len(sketch.rows)
	fmt.Printf("%d rows of %d: %s counters for %s different videos\n", d, sketch.w, comma(d*int(sketch.w)), comma(len(truth)))
	for _, key := range largest(top, 5) {
		fmt.Printf("  %-8s sketch %6s  truth %6s\n", key, comma(top[key]), comma(truth[key]))
	}
	found := 0
	for _, key := range largest(truth, 10) {
		if _, known := top[key]; known {
			found++
		}
	}
	fmt.Println("of the ten real favourites it found", found)
	total, most, within, tooLow, rare := 0, 0, 0, false, ""
	for _, key := range order {
		surplus := sketch.Count(key) - truth[key]
		total += surplus
		most = max(most, surplus)
		tooLow = tooLow || surplus < 0
		if surplus <= 200 {
			within++
		}
		if rare == "" && truth[key] == 1 {
			rare = key
		}
	}
	videos := float64(len(truth))
	fmt.Printf("never too low: %t, average surplus %.1f, largest %d\n", !tooLow, float64(total)/videos, most)
	fmt.Printf("promised: at most 200 too much in 99%% of the cases. kept for %.3f%%\n", 100*float64(within)/videos)
	fmt.Println("a video that was seen once: the sketch says", sketch.Count(rare))
}
