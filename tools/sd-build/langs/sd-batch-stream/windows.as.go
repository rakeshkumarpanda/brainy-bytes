//== starter
type event struct {
	source         string
	minute, amount int
}

// A window holds two numbers: the start and the sum.
type window [2]int

// both puts the two results of stream into one list, so that the tests can print them.
func both(closed []window, dropped int) []any { return []any{closed, dropped} }

func stream(events []event, size, slack int) (closed []window, dropped int) {
	closed = []window{}
	// your code here
	return closed, dropped
}
//== solution
import (
	"maps"
	"slices"
)

type event struct {
	source         string
	minute, amount int
}

// A window holds two numbers: the start and the sum.
type window [2]int

// both puts the two results of stream into one list, so that the tests can print them.
func both(closed []window, dropped int) []any { return []any{closed, dropped} }

func stream(events []event, size, slack int) (closed []window, dropped int) {
	const never = -1_000_000 // far below every minute
	closed = []window{}
	newest := map[string]int{}
	for _, e := range events {
		newest[e.source] = never // nothing seen yet from any source
	}
	sums, mark := map[int]int{}, never
	for _, e := range events {
		start := e.minute - e.minute%size
		if start+size <= mark {
			dropped += e.amount
		} else {
			sums[start] += e.amount
		}
		newest[e.source] = max(newest[e.source], e.minute)
		slowest := e.minute
		for _, minute := range newest {
			slowest = min(slowest, minute)
		}
		mark = max(mark, slowest-slack)
		for _, start := range slices.Sorted(maps.Keys(sums)) {
			if start+size <= mark {
				closed = append(closed, window{start, sums[start]})
				delete(sums, start)
			}
		}
	}
	return closed, dropped
}
//== tests
both(stream([]event{{"A", 1, 5}, {"A", 6, 1}}, 5, 0))
both(stream([]event{{"A", 1, 5}, {"A", 6, 1}, {"A", 2, 7}}, 5, 0))
both(stream([]event{{"A", 1, 5}, {"A", 6, 1}, {"A", 2, 7}, {"A", 8, 1}}, 5, 3))
both(stream([]event{{"A", 1, 1}, {"A", 20, 1}, {"B", 3, 1}}, 5, 0))
both(stream([]event{{"A", 1, 1}, {"B", 2, 2}, {"A", 12, 3}, {"B", 11, 4}, {"B", 7, 9}}, 5, 0))
both(stream(nil, 5, 0))
