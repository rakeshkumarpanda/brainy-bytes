package main

import (
	"fmt"
	"time"
)

func main() {
	ist := time.FixedZone("IST", 5*3600+30*60)
	t := time.Date(2026, time.December, 3, 14, 7, 9, 0, ist)

	fmt.Println(t.Format(time.RFC3339))
	fmt.Println(t.Format(time.DateTime))
	fmt.Println(t.Format("02 Jan 2006, 3:04 PM"))
	fmt.Println(t.Format("Monday, 2 January"))
	fmt.Println(t.UTC().Format(time.Kitchen))

	p, err := time.Parse(time.DateOnly, "2026-08-19")
	fmt.Println(p.Weekday(), p.YearDay(), err)
	_, err = time.Parse(time.DateOnly, "19/08/2026")
	fmt.Println(err != nil)
}
