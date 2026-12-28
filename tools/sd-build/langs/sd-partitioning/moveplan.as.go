//== starter
import "strings"

// Machine is one line of the table. The table is a slice, because its order counts.
type Machine struct {
	Name  string
	Boxes []int
}

type Move struct {
	Box      int
	From, To string
}

// lists writes every move as a list of three values, so that the tests can print them.
func lists(moves []Move) [][]any {
	rows := [][]any{}
	for _, m := range moves {
		rows = append(rows, []any{m.Box, m.From, m.To})
	}
	return rows
}

// eight is the table of the last test: eight machines with 15 boxes each.
func eight() []Machine {
	var table []Machine
	for i, name := range strings.Split("abcdefgh", "") {
		boxes := make([]int, 15)
		for n := range boxes {
			boxes[n] = i*15 + n
		}
		table = append(table, Machine{name, boxes})
	}
	return table
}

func plan(table []Machine, machines []string) []Move {
	// your code here
	return nil
}
//== solution
import (
	"slices"
	"strings"
)

// Machine is one line of the table. The table is a slice, because its order counts.
type Machine struct {
	Name  string
	Boxes []int
}

type Move struct {
	Box      int
	From, To string
}

// lists writes every move as a list of three values, so that the tests can print them.
func lists(moves []Move) [][]any {
	rows := [][]any{}
	for _, m := range moves {
		rows = append(rows, []any{m.Box, m.From, m.To})
	}
	return rows
}

// eight is the table of the last test: eight machines with 15 boxes each.
func eight() []Machine {
	var table []Machine
	for i, name := range strings.Split("abcdefgh", "") {
		boxes := make([]int, 15)
		for n := range boxes {
			boxes[n] = i*15 + n
		}
		table = append(table, Machine{name, boxes})
	}
	return table
}

func plan(table []Machine, machines []string) []Move {
	have, target := map[string]int{}, map[string]int{}
	total := 0
	for _, m := range table {
		have[m.Name] = len(m.Boxes)
		total += len(m.Boxes)
	}
	base, extra := total/len(machines), total%len(machines)
	byLoad := slices.Clone(machines)
	slices.SortStableFunc(byLoad, func(a, b string) int { return have[b] - have[a] })
	for i, name := range byLoad {
		target[name] = base
		if i < extra {
			target[name]++
		}
	}

	var spare []Move // the receiver is still open
	for _, m := range table {
		for i := len(m.Boxes) - 1; i >= target[m.Name]; i-- {
			spare = append(spare, Move{Box: m.Boxes[i], From: m.Name})
		}
	}
	var moves []Move
	for _, name := range machines {
		for missing := target[name] - have[name]; missing > 0; missing-- {
			next := spare[0]
			spare = spare[1:]
			next.To = name
			moves = append(moves, next)
		}
	}
	return moves
}
//== tests
lists(plan([]Machine{{"a", []int{0, 1, 2}}, {"b", []int{3, 4, 5}}}, []string{"a", "b", "c"}))
lists(plan([]Machine{{"a", []int{0, 1}}, {"b", []int{2, 3}}}, []string{"a", "b"}))
lists(plan([]Machine{{"a", []int{0, 1}}, {"b", []int{2, 3}}, {"c", []int{4, 5}}}, []string{"a", "b"}))
lists(plan([]Machine{{"a", []int{0, 1, 2, 3, 4}}, {"b", nil}}, []string{"a", "b"}))
len(plan(eight(), strings.Split("abcdefghijkl", "")))
