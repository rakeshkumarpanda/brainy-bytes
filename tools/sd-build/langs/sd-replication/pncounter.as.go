//== starter
type Counts map[string]int

type State struct{ Plus, Minus Counts }

func change(state State, me string, n int) State {
	// your code here
	return state
}

func merge(a, b State) State {
	// your code here
	return a
}

func value(state State) int {
	// your code here
	return 0
}

// parts puts the two maps into one list, so that the tests can print them.
func parts(s State) []Counts { return []Counts{s.Plus, s.Minus} }

// oldAfterChange calls change and then returns the old state. The last test uses it.
func oldAfterChange(s State, me string, n int) State {
	change(s, me, n)
	return s
}
//== solution
import "maps"

type Counts map[string]int

type State struct{ Plus, Minus Counts }

func change(state State, me string, n int) State {
	plus, minus := maps.Clone(state.Plus), maps.Clone(state.Minus)
	if n > 0 {
		plus[me] += n
	} else if n < 0 {
		minus[me] -= n
	}
	return State{plus, minus}
}

func larger(x, y Counts) Counts {
	all := maps.Clone(x)
	for device, n := range y {
		all[device] = max(all[device], n)
	}
	return all
}

func merge(a, b State) State {
	return State{larger(a.Plus, b.Plus), larger(a.Minus, b.Minus)}
}

func value(state State) int {
	total := 0
	for _, n := range state.Plus {
		total += n
	}
	for _, n := range state.Minus {
		total -= n
	}
	return total
}

// parts puts the two maps into one list, so that the tests can print them.
func parts(s State) []Counts { return []Counts{s.Plus, s.Minus} }

// oldAfterChange calls change and then returns the old state. The last test uses it.
func oldAfterChange(s State, me string, n int) State {
	change(s, me, n)
	return s
}
//== tests
value(change(State{Counts{}, Counts{}}, "a", 5))
value(change(change(State{Counts{}, Counts{}}, "a", 5), "a", -7))
parts(merge(State{Counts{"a": 5}, Counts{}}, State{Counts{"a": 3, "b": 2}, Counts{"a": 1}}))
value(merge(merge(State{Counts{"a": 5}, Counts{}}, State{Counts{"b": 2}, Counts{"b": 1}}), State{Counts{"b": 2}, Counts{"b": 1}}))
parts(oldAfterChange(State{Counts{"a": 1}, Counts{}}, "a", 1))
