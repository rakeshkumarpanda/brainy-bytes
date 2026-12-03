package main

import "fmt"

func kind(day string) string {
	switch day {
	case "Sat", "Sun":
		return "weekend"
	case "Mon", "Tue", "Wed", "Thu", "Fri":
		return "weekday"
	default:
		return "not a day"
	}
}

func bmi(w, h float64) string {
	b := w / (h * h)
	switch {
	case b < 18.5:
		return "under"
	case b < 25:
		return "normal"
	default:
		return "over"
	}
}

func main() {
	fmt.Println(kind("Sun"), kind("Wed"), kind("Moon"))
	fmt.Println(bmi(60, 1.70), bmi(90, 1.70))
}
