//== starter
type point struct{ time, value int }

// A window holds four numbers: count, low, high and total.
type window [4]int

func rollup(points []point, seconds int) map[int]window {
	// your code here
	return nil
}

// average returns nil for an empty map, that is why the result is a pointer.
func average(windows map[int]window) *float64 {
	// your code here
	wrong := -1.0
	return &wrong
}
//== solution
import "math"

type point struct{ time, value int }

// A window holds four numbers: count, low, high and total.
type window [4]int

func rollup(points []point, seconds int) map[int]window {
	windows := map[int]window{}
	for _, p := range points {
		start := p.time / seconds * seconds
		w, ok := windows[start]
		if !ok {
			w = window{0, p.value, p.value, 0}
		}
		windows[start] = window{w[0] + 1, min(w[1], p.value), max(w[2], p.value), w[3] + p.value}
	}
	return windows
}

// average returns nil for an empty map, that is why the result is a pointer.
func average(windows map[int]window) *float64 {
	if len(windows) == 0 {
		return nil
	}
	count, total := 0, 0
	for _, w := range windows {
		count += w[0]
		total += w[3]
	}
	result := math.Round(float64(total)/float64(count)*100) / 100
	return &result
}
//== tests
rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60)
average(rollup([]point{{0, 10}, {30, 20}, {75, 60}}, 60))
average(rollup([]point{{5, 1}, {6, 2}, {7, 3}, {100, 10}}, 10))
average(nil)
