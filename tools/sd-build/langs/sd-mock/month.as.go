//== starter
type report struct {
	id, customer       string
	month, calls, late int
}

// bills returns rows of customer, month of the bill and sum of calls.
func bills(reports []report, wait int) [][]any {
	// your code here
	return [][]any{{"?", 0, 0}}
}
//== solution
import (
	"cmp"
	"slices"
)

type report struct {
	id, customer       string
	month, calls, late int
}

type key struct {
	customer string
	month    int
}

// bills returns rows of customer, month of the bill and sum of calls.
func bills(reports []report, wait int) [][]any {
	seen := map[string]bool{}
	sums := map[key]int{}
	for _, r := range reports {
		if seen[r.id] {
			continue
		}
		seen[r.id] = true
		month := r.month
		if r.late > wait {
			month++
		}
		sums[key{r.customer, month}] += r.calls
	}
	var keys []key
	for k := range sums {
		keys = append(keys, k)
	}
	slices.SortFunc(keys, func(a, b key) int {
		return cmp.Or(cmp.Compare(a.customer, b.customer), cmp.Compare(a.month, b.month))
	})
	rows := [][]any{}
	for _, k := range keys {
		rows = append(rows, []any{k.customer, k.month, sums[k]})
	}
	return rows
}
//== tests
bills([]report{{"a", "Kaya", 3, 500, 0}, {"a", "Kaya", 3, 500, 1}, {"b", "Kaya", 3, 200, 9}}, 3)
bills([]report{{"a", "Kaya", 3, 500, 2}, {"b", "Ortiz", 3, 100, 0}, {"c", "Kaya", 4, 50, 0}}, 3)
bills([]report{{"a", "Kaya", 3, 500, 5}, {"b", "Kaya", 4, 70, 0}}, 0)
bills(nil, 3)
