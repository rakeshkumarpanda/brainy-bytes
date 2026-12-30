//== starter
type transaction struct{ reads, writes string } // every letter is the name of a row

func order(transactions []transaction) []int {
	// your code here. Return nil if there is no order
	var result []int
	for i := range transactions {
		result = append(result, i)
	}
	return result
}
//== solution
import "strings"

type transaction struct{ reads, writes string } // every letter is the name of a row

func order(transactions []transaction) []int {
	n := len(transactions)
	before := make([]map[int]bool, n) // who must run before each one
	for i := range before {
		before[i] = map[int]bool{}
	}
	for a, first := range transactions {
		for b, second := range transactions {
			if a == b {
				continue
			}
			if strings.ContainsAny(first.writes, second.writes) {
				return nil
			}
			if strings.ContainsAny(first.reads, second.writes) {
				before[b][a] = true
			}
		}
	}
	var result []int
	done := make([]bool, n)
	for len(result) < n {
		next := -1
		for i := n - 1; i >= 0; i-- { // from the back, so the smallest free one stays
			free := !done[i]
			for a := range before[i] {
				free = free && done[a]
			}
			if free {
				next = i
			}
		}
		if next < 0 {
			return nil // everybody waits for somebody else: a circle
		}
		done[next] = true
		result = append(result, next)
	}
	return result
}
//== tests
order([]transaction{{"xy", "x"}, {"xy", "y"}})
order([]transaction{{"y", "a"}, {"z", "y"}, {"", "z"}})
order([]transaction{{"", "z"}, {"z", "y"}, {"y", "a"}})
order([]transaction{{"a", "a"}, {"b", "b"}})
order([]transaction{{"", "x"}, {"", "x"}})
order([]transaction{{"b", "a"}, {"c", "b"}, {"a", "c"}})
