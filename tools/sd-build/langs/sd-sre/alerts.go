//@note A rule is a struct with a name and a function. The function gets a minute and says true or false.
//@varies The random numbers are others than those of Python, so the sixty hiccups lie at other minutes. The seed is chosen so that the counts are the same as in the text.
// Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
package main

import (
	"fmt"
	"math/rand/v2"
)

const (
	minutes   = 30 * 24 * 60
	perMinute = 1000
	budget    = 0.001
)

var total [minutes + 1]float64

type trouble struct {
	name          string
	start, length int
	share         float64
}

type alarm struct{ start, end int }

type rule struct {
	name  string
	rings func(minute int) bool
}

// burn says how many times too fast the budget was used over the last window.
//@ With a running total, each window is one subtraction.
func burn(minute, window int) float64 {
	from := max(0, minute+1-window)
	return (total[minute+1] - total[from]) / float64(window*perMinute) / budget
}

// pair asks two windows, and both must agree.
//@ The rule of the two people at the bathtub.
func pair(minute, long, short int, limit float64) bool {
	return burn(minute, long) >= limit && burn(minute, short) >= limit
}

func (r rule) alarms() []alarm {
	var found []alarm
	on := false
	for m := range minutes {
		now := r.rings(m)
		if now && !on {
			found = append(found, alarm{m, minutes})
		}
		if on && !now {
			found[len(found)-1].end = m
		}
		on = now
	}
	return found
}

func main() {
	random := rand.New(rand.NewPCG(57, 57))
	var rate [minutes]float64
	for m := range rate {
		rate[m] = 0.0002 // the usual share of failures
	}
	//@ Toast: short, harmless and frequent.
	for range 60 { // sixty short hiccups that heal by themselves
		rate[random.IntN(minutes)] = 0.03
	}
	//@ Start, length in minutes and share of failures.
	troubles := []trouble{
		{"outage", 10_000, 10, 1.0},
		{"bad release", 20_000, 90, 0.02},
		{"slow leak", 30_000, 4000, 0.0025},
	}
	for _, t := range troubles {
		for m := t.start; m < t.start+t.length; m++ {
			rate[m] = t.share
		}
	}

	for m, r := range rate {
		total[m+1] = total[m] + r*perMinute
	}
	fmt.Printf("budget used in the month: %.0f%%\n", 100*total[minutes]/(minutes*perMinute*budget))

	rules := []rule{
		{"5 min over the goal", func(m int) bool { return burn(m, 5) >= 1 }},
		{"36 h over the goal ", func(m int) bool { return burn(m, 36*60) >= 1 }},
		{"1 h at 14.4        ", func(m int) bool { return burn(m, 60) >= 14.4 }},
		//@ The first two rows of the table in the Workbook.
		{"two pairs that page", func(m int) bool { return pair(m, 60, 5, 14.4) || pair(m, 360, 30, 6) }},
		//@ The third row, which writes a ticket.
		{"3 day pair, ticket ", func(m int) bool { return pair(m, 4320, 360, 1) }},
	}
	fmt.Print("rule                 alarms  false")
	for _, t := range troubles {
		fmt.Printf("   %17s", t.name)
	}
	fmt.Println()
	for _, r := range rules {
		alarms := r.alarms()
		real, cells := 0, ""
		for _, t := range troubles {
			cell := "missed"
			for _, a := range alarms {
				after := a.start - t.start
				if after >= 0 && after < t.length+60 {
					real++
				}
				if after >= 0 && after < t.length && cell == "missed" {
					cell = fmt.Sprintf("%4d min, +%4d", after+1, max(0, a.end-t.start-t.length))
				}
			}
			cells += fmt.Sprintf("   %17s", cell)
		}
		fmt.Printf("%s  %5d  %5d%s\n", r.name, len(alarms), len(alarms)-real, cells)
	}
}
