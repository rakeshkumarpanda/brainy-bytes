//@note A player is a function that gets the speed and the buffer and returns a size. The three of them stand in a slice with their names, because a map in Go has no fixed order.
// Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
package main

import "fmt"

var line = []float64{7, 7, 5, 1, 1, 1, 7, 7, 1, 1, 7} // megabit per second while piece number n is loading
var sizes = []float64{1, 2.5, 5}                      // megabit for each second of film

func stubborn(speed, buffer float64) float64 {
	return 5
}

func bySpeed(speed, buffer float64) float64 {
	best := sizes[0]
	for _, size := range sizes {
		if size <= 0.8*speed {
			best = size
		}
	}
	return best
}

func byBuffer(speed, buffer float64) float64 {
	switch {
	case buffer < 8:
		return sizes[0]
	case buffer < 14:
		return sizes[1]
	}
	return sizes[2]
}

func watch(choose func(speed, buffer float64) float64) (stop float64, shown []float64) {
	buffer, speed := 0.0, 0.0
	for n, now := range line {
		size := choose(speed, buffer)
		load := 4 * size / now // seconds until the piece is here
		if n > 0 {             // the wait before the first picture is not counted
			stop += max(0, load-buffer)
			buffer = max(0, buffer-load)
		}
		buffer = min(buffer+4, 20)
		speed = now
		shown = append(shown, size)
	}
	return stop, shown
}

func main() {
	players := []struct {
		name   string
		choose func(speed, buffer float64) float64
	}{{"stubborn", stubborn}, {"by_speed", bySpeed}, {"by_buffer", byBuffer}}
	for _, player := range players {
		stop, shown := watch(player.choose)
		sum := 0.0
		for _, size := range shown {
			sum += size
		}
		fmt.Printf("%-9s stands still %4.1f s, average %.1f megabit\n", player.name, stop, sum/float64(len(shown)))
		fmt.Print("         ")
		for _, size := range shown {
			fmt.Print(" ", size)
		}
		fmt.Println()
	}
}
