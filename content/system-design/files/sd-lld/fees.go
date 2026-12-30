// 8.14 The low level design round
// Program "fees" in Go, from the Brainy Bytes System Design subject.
// Run it with go run fees.go.

// The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
package main

import "fmt"

type Fee interface {
	Cents(minutes int) int
}

type HourlyFee struct{}

func (*HourlyFee) Cents(minutes int) int {
	m := max(minutes, 1)
	days, hours := m/1440, (m%1440+59)/60
	if hours == 0 {
		return days * 2000
	}
	return days*2000 + min(2000, 300+200*(hours-1))
}

// FreeStart is the wish "the first ten minutes should be free".
type FreeStart struct {
	inner   Fee
	minutes int
}

func (f *FreeStart) Cents(minutes int) int {
	if minutes <= f.minutes {
		return 0
	}
	return f.inner.Cents(minutes)
}

// Resident is the wish "people who live here pay half".
type Resident struct{ inner Fee }

func (r *Resident) Cents(minutes int) int { return r.inner.Cents(minutes) / 2 }

// AtMost is the wish "but on Sundays never more than 4.00".
type AtMost struct {
	inner Fee
	limit int
}

func (a *AtMost) Cents(minutes int) int { return min(a.limit, a.inner.Cents(minutes)) }

func main() {
	plain := &HourlyFee{}
	rules := []struct {
		name string
		fee  Fee
	}{
		{"plain", plain},
		{"free start", &FreeStart{plain, 10}},
		{"resident", &Resident{&FreeStart{plain, 10}}},
		{"resident Sunday", &AtMost{&Resident{&FreeStart{plain, 10}}, 400}},
	}
	stays := []int{8, 60, 61, 300}
	fmt.Printf("%-16s", "minutes")
	for _, m := range stays {
		fmt.Printf(" %5d", m)
	}
	fmt.Println()
	for _, rule := range rules {
		fmt.Printf("%-16s", rule.name)
		for _, m := range stays {
			fmt.Printf(" %5d", rule.fee.Cents(m))
		}
		fmt.Println()
	}
}
