package main

import (
	"fmt"
	"time"
)

func main() {
	d := 90 * time.Minute
	fmt.Println(d, d.Hours(), int64(d))

	start := time.Date(2026, 12, 3, 9, 0, 0, 0, time.UTC)
	end := start.Add(7*time.Hour + 45*time.Minute)
	fmt.Println(end.Format(time.TimeOnly), end.Sub(start))
	fmt.Println(end.After(start), start.Equal(start.UTC()))

	jan31 := time.Date(2026, 1, 31, 0, 0, 0, 0, time.UTC)
	fmt.Println(jan31.AddDate(0, 1, 0).Format(time.DateOnly))

	fmt.Println(time.Duration(1500) * time.Millisecond)
	fmt.Println((95 * time.Second).Truncate(time.Minute), (95 * time.Second).Round(time.Minute))
	dd, _ := time.ParseDuration("1h15m30s")
	fmt.Println(dd.Seconds())
}
