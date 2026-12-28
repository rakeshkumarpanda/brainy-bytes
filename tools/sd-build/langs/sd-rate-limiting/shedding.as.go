//== starter
type Request struct{ Class, Cost int }

func shed(requests []Request, capacity int) []int {
	// your code here. sort.SliceStable keeps the order of equal elements, sort.Slice does not
	return []int{-1}
}
//== solution
import "sort"

type Request struct{ Class, Cost int }

func shed(requests []Request, capacity int) []int {
	order := make([]int, len(requests))
	for i := range order {
		order[i] = i
	}
	sort.SliceStable(order, func(a, b int) bool {
		return requests[order[a]].Class < requests[order[b]].Class
	})
	taken := []int{}
	for _, i := range order {
		if cost := requests[i].Cost; cost <= capacity {
			capacity -= cost
			taken = append(taken, i)
		}
	}
	sort.Ints(taken)
	return taken
}
//== tests
shed([]Request{{1, 1}, {0, 1}, {2, 1}, {0, 1}}, 3)
shed([]Request{{2, 5}, {1, 5}, {0, 5}}, 10)
shed([]Request{{0, 8}, {0, 5}, {1, 2}}, 10)
shed([]Request{{0, 1}}, 0)
shed([]Request{}, 5)
