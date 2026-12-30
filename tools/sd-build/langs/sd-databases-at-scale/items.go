//@note A partition is a slice that stays sorted. The function sort.Search does the halving that bisect does in the Python version.
//@varies The random numbers of Go are others than those of Python, so the number of open orders and of orders in March is another one. The read units are the same, because every order has the same size.
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
	"sort"
	"strings"
)

type item struct {
	sk   string
	data map[string]string
}

// place is the first place in the sorted items where this sort key could stand.
func place(items []item, sk string) int {
	return sort.Search(len(items), func(i int) bool { return items[i].sk >= sk })
}

// Table keeps items in partitions by pk, sorted by sk inside a partition.
type Table map[string][]item

func (t Table) Put(pk, sk string, data map[string]string) {
	t[pk] = slices.Insert(t[pk], place(t[pk], sk), item{sk, data})
}

func (t Table) Query(pk, prefix string) []item {
	part := t[pk]
	return part[place(part, prefix):place(part, prefix+"\uffff")]
}

// Newest returns the last items of a query, the newest one first.
func (t Table) Newest(pk, prefix string, limit int) []item {
	found := slices.Clone(t.Query(pk, prefix))
	slices.Reverse(found)
	return found[:min(limit, len(found))]
}

func size(items []item) int {
	bytes := 0
	for _, it := range items {
		bytes += len(it.sk)
		for name, value := range it.data {
			bytes += len(name) + len(value)
		}
	}
	return bytes
}

func units(items []item) int { // strongly consistent: 4 KB for each unit, rounded up for the whole answer
	return (size(items) + 4095) / 4096
}

func show(what string, items []item) {
	fmt.Printf("%-24s %3d items %6d bytes %d read units\n", what, len(items), size(items), units(items))
}

func comma(n int) string {
	return fmt.Sprintf("%d,%03d", n/1000, n%1000)
}

func main() {
	random := rand.New(rand.NewPCG(4, 4))
	states := []string{"paid", "paid", "paid", "open"}
	text := strings.Repeat("x", 350)
	shop := Table{}
	for c := range 2000 {
		pk := fmt.Sprintf("CUSTOMER#%d", c)
		shop.Put(pk, "PROFILE", map[string]string{"name": fmt.Sprintf("customer %d", c), "city": "Pune"})
		for n := range 30 {
			sk := fmt.Sprintf("ORDER#2026-%02d-%02d#%04d", 1+random.IntN(12), 1+random.IntN(28), n)
			shop.Put(pk, sk, map[string]string{"status": states[random.IntN(4)], "text": text})
		}
	}

	show("the profile", shop.Query("CUSTOMER#42", "PROFILE"))
	show("the ten newest orders", shop.Newest("CUSTOMER#42", "ORDER#", 10))
	show("orders of March", shop.Query("CUSTOMER#42", "ORDER#2026-03"))
	show("profile and all orders", shop.Query("CUSTOMER#42", ""))

	// a question that nobody planned for: all open orders of the whole shop
	var seen []item
	months := Table{}
	open := 0
	for pk, part := range shop {
		seen = append(seen, part...)
		for _, it := range part {
			if it.data["status"] == "open" {
				open++
				// one more item for each open order, in partitions of its own, one for each month
				months.Put("OPEN#"+it.sk[6:13], it.sk[14:]+pk, map[string]string{"customer": pk})
			}
		}
	}
	fmt.Printf("all open orders: %s found, %s items read, %s read units\n", comma(open), comma(len(seen)), comma(units(seen)))

	// the same question, asked with the items that were added
	june := months.Query("OPEN#2026-06", "")
	fmt.Printf("open orders of June: %d items, %d read units\n", len(june), units(june))
}
