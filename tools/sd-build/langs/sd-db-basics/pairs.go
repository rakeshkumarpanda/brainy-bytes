// @note The phone book is a map. It finds a name by its number at once, as a dictionary does in Python. The function slices.Equal compares two slices of structs by their content.
// Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type customer struct {
	id   int
	name string
}

type order struct{ id, customerID int }

type line struct {
	orderID int
	name    string
}

func show(lines []line) string {
	var texts []string
	for _, l := range lines {
		texts = append(texts, fmt.Sprintf("(%d, %s)", l.orderID, l.name))
	}
	return "[" + strings.Join(texts, ", ") + "]"
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	customers := []customer{{1, "Asha"}, {2, "Bilal"}, {3, "Chen"}, {4, "Dina"}}
	orders := []order{{101, 1}, {102, 1}, {103, 2}, {104, 4}, {105, 2}, {106, 1}}

	looks := 0
	var nested []line
	for _, o := range orders {
		for _, c := range customers {
			looks++
			if c.id == o.customerID {
				nested = append(nested, line{o.id, c.name})
			}
		}
	}
	fmt.Println("nested loop:", show(nested))
	fmt.Println("  comparisons:", looks)

	phoneBook := map[int]string{} // customer id -> name
	for _, c := range customers {
		phoneBook[c.id] = c.name
	}
	var hashed []line
	for _, o := range orders {
		hashed = append(hashed, line{o.id, phoneBook[o.customerID]})
	}
	fmt.Println("hash join gives the same result:", slices.Equal(hashed, nested))
	fmt.Println("  rows touched:", len(customers)+len(orders))

	bigC, bigO := 10_000, 200_000
	fmt.Printf("with %s customers and %s orders: %s comparisons against %s rows touched\n",
		thousands(bigC), thousands(bigO), thousands(bigC*bigO), thousands(bigC+bigO))
}
