//@note The coordinator sorts what it got and keeps the front. Python has heapq.nlargest for this step. For millions of hits take the package container/heap.
// One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
	"sort"
)

const size = 10 // results on one page

func highestFirst(scores []float64) []float64 {
	sort.Sort(sort.Reverse(sort.Float64Slice(scores)))
	return scores
}

// page returns the hits of one page and how many hits the shards had to send for it.
func page(shards [][]float64, number int) ([]float64, int) {
	need := number * size // a shard cannot know which of its hits are too low
	var sent []float64
	for _, hits := range shards {
		sent = append(sent, hits[:need]...)
	}
	return highestFirst(sent)[need-size : need], len(sent)
}

func after(shards [][]float64, score float64) ([]float64, int) {
	var sent []float64
	for _, hits := range shards {
		from := 0
		for hits[from] >= score { // a real shard jumps there
			from++
		}
		sent = append(sent, hits[from:from+size]...)
	}
	return highestFirst(sent)[:size], len(sent)
}

func main() {
	random := rand.New(rand.NewPCG(2, 2))
	var shards [][]float64
	var all []float64
	for range 5 {
		scores := make([]float64, 20_000)
		for i := range scores {
			scores[i] = random.Float64()
		}
		shards = append(shards, highestFirst(scores))
		all = append(all, scores...)
	}
	truth := highestFirst(all)
	for _, number := range []int{1, 10, 1000} {
		hits, sent := page(shards, number)
		right := slices.Equal(hits, truth[number*10-10:number*10])
		fmt.Printf("page %5d: right %t, hits sent by all shards %6d\n", number, right, sent)
	}
	before, _ := page(shards, 999)
	hits, sent := after(shards, before[size-1])
	fmt.Printf("page  1000 with a bookmark: right %t, hits sent %d\n", slices.Equal(hits, truth[9990:10000]), sent)
}
