//== starter
type offer struct{ price, number, shares int }

// trade holds the number, the shares and the price, in this order.
type trade [3]int

func buy(sells []offer, shares, limit int) []trade {
	// your code here
	return []trade{}
}
//== solution
import (
	"cmp"
	"slices"
)

type offer struct{ price, number, shares int }

// trade holds the number, the shares and the price, in this order.
type trade [3]int

func buy(sells []offer, shares, limit int) []trade {
	trades := []trade{}
	// The best price comes first, and at the same price the smaller number.
	sorted := slices.Clone(sells)
	slices.SortFunc(sorted, func(a, b offer) int {
		return cmp.Or(cmp.Compare(a.price, b.price), cmp.Compare(a.number, b.number))
	})
	for _, o := range sorted {
		if o.price > limit || shares == 0 {
			break
		}
		n := min(shares, o.shares)
		trades = append(trades, trade{o.number, n, o.price})
		shares -= n
	}
	return trades
}
//== tests
buy([]offer{{102, 1, 5}, {101, 2, 3}, {101, 3, 4}}, 5, 101)
buy([]offer{{103, 1, 4}, {101, 2, 3}, {102, 3, 5}}, 10, 103)
buy([]offer{{105, 1, 5}, {104, 2, 2}}, 6, 100)
