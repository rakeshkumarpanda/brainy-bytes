package main

import (
	"fmt"
	"time"
	_ "time/tzdata"
)

func main() {
	kol, err := time.LoadLocation("Asia/Kolkata")
	if err != nil {
		fmt.Println(err)
		return
	}
	lon, _ := time.LoadLocation("Europe/London")
	ny, _ := time.LoadLocation("America/New_York")

	meet := time.Date(2026, 12, 3, 9, 0, 0, 0, kol)
	for _, z := range []*time.Location{kol, lon, ny, time.UTC} {
		fmt.Printf("%-16s %s\n", z, meet.In(z).Format("Mon 15:04"))
	}
	fmt.Println(meet.Equal(meet.In(ny)))
}
