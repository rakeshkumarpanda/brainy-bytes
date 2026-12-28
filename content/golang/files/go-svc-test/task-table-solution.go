package main

import "fmt"

func valid(year int) bool { return year >= 1450 && year <= 2026 }

func main() {
	cases := []struct {
		year int
		want bool
	}{
		{1449, false},
		{1450, true},
		{2026, true},
		{2027, false},
	}
	n, ok := 0, 0
	for _, c := range cases {
		n++
		if valid(c.year) {
			ok++
		}
		if valid(c.year) != c.want {
			fmt.Println("FAIL", c.year)
		}
	}
	fmt.Printf("%d cases, %d valid\n", n, ok)
}
