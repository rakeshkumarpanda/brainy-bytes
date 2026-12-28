//== starter
// pair puts the two results of player into one list, so that the tests can print them.
func pair(chosen []float64, still float64) []any { return []any{chosen, still} }

func player(line, sizes []float64) (chosen []float64, still float64) {
	// your code here
	return nil, 0
}
//== solution
import (
	"math"
	"slices"
)

// pair puts the two results of player into one list, so that the tests can print them.
func pair(chosen []float64, still float64) []any { return []any{chosen, still} }

func player(line, sizes []float64) (chosen []float64, still float64) {
	buffer := 0.0
	for n, speed := range line {
		size := slices.Min(sizes)
		for _, s := range sizes {
			if n > 0 && s <= 0.8*line[n-1] {
				size = max(size, s)
			}
		}
		chosen = append(chosen, size)
		if n > 0 {
			load := 4 * size / speed
			still += max(0, load-buffer)
			buffer = max(0, buffer-load)
		}
		buffer += 4
	}
	return chosen, math.Round(still*10) / 10
}
//== tests
pair(player([]float64{7, 7, 1}, []float64{1, 2.5, 5}))
pair(player([]float64{5, 5, 2, 1}, []float64{1, 2.5, 5}))
pair(player([]float64{1, 1, 1}, []float64{2, 4}))
