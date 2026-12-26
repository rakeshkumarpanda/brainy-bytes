package main

import "fmt"

func valid(year int) bool { return year >= 1450 && year <= 2026 }

func main() {
	cases := []struct {
		year int
		want bool
	}{
		{1450, true},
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
