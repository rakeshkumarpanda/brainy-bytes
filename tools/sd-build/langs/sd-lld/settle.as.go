//== starter
type Expense struct {
	Payer  string
	Cents  int
	People []string
}

func settle(expenses []Expense) [][]any {
	// your code here. A payment is []any{from, to, cents}
	return [][]any{{"", "", 0}}
}
//== solution
import (
	"maps"
	"slices"
)

type Expense struct {
	Payer  string
	Cents  int
	People []string
}

func settle(expenses []Expense) [][]any {
	balance := map[string]int{}
	for _, e := range expenses {
		balance[e.Payer] += e.Cents
		for i, person := range e.People {
			balance[person] -= e.Cents / len(e.People)
			if i < e.Cents%len(e.People) {
				balance[person]-- // one of the cents that are left over
			}
		}
	}
	names := slices.Sorted(maps.Keys(balance)) // in the order of the alphabet, so the first of two equal ones wins
	plan := [][]any{}
	for len(names) > 0 {
		poor, rich := names[0], names[0]
		for _, p := range names {
			if balance[p] < balance[poor] {
				poor = p
			}
			if balance[p] > balance[rich] {
				rich = p
			}
		}
		cents := min(-balance[poor], balance[rich])
		if cents <= 0 {
			break
		}
		balance[poor] += cents
		balance[rich] -= cents
		plan = append(plan, []any{poor, rich, cents})
	}
	return plan
}
//== tests
settle([]Expense{{"Ana", 9000, []string{"Ana", "Ben", "Cem"}}})
settle([]Expense{{"Ana", 1000, []string{"Ana", "Ben", "Cem"}}, {"Ben", 100, []string{"Cem"}}})
settle([]Expense{{"Ana", 500, []string{"Ben"}}, {"Ben", 500, []string{"Ana"}}})
settle([]Expense{{"Ana", 500, []string{"Ben"}}, {"Ben", 500, []string{"Cem"}}})
