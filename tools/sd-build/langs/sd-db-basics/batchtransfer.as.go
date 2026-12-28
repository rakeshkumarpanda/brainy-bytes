//== starter
type transfer struct {
	source, target string
	amount         int
}

// both puts the two results of runBatch into one list, so that the tests can print them.
func both(accounts map[string]int, done []bool) []any { return []any{accounts, done} }

func runBatch(accounts map[string]int, transactions [][]transfer) (map[string]int, []bool) {
	// your code here
	return accounts, nil
}
//== solution
type transfer struct {
	source, target string
	amount         int
}

// both puts the two results of runBatch into one list, so that the tests can print them.
func both(accounts map[string]int, done []bool) []any { return []any{accounts, done} }

func copyOf(accounts map[string]int) map[string]int {
	result := map[string]int{}
	for name, balance := range accounts {
		result[name] = balance
	}
	return result
}

// apply carries out all transfers on the draft and says if every one was allowed.
func apply(draft map[string]int, transfers []transfer) bool {
	for _, t := range transfers {
		balance, known := draft[t.source]
		if _, target := draft[t.target]; !known || !target || balance < t.amount {
			return false
		}
		draft[t.source] -= t.amount
		draft[t.target] += t.amount
	}
	return true
}

func runBatch(accounts map[string]int, transactions [][]transfer) (map[string]int, []bool) {
	state := copyOf(accounts)
	done := []bool{}
	for _, transfers := range transactions {
		draft := copyOf(state)
		ok := apply(draft, transfers)
		if ok {
			state = draft
		}
		done = append(done, ok)
	}
	return state, done
}
//== tests
both(runBatch(map[string]int{"a": 100, "b": 0}, [][]transfer{{{"a", "b", 60}}, {{"a", "b", 60}}}))
both(runBatch(map[string]int{"a": 100, "b": 0, "c": 0}, [][]transfer{{{"a", "b", 50}, {"b", "c", 70}}, {{"a", "c", 10}}}))
both(runBatch(map[string]int{"a": 5}, [][]transfer{{{"a", "x", 1}}}))
both(runBatch(map[string]int{"a": 5}, nil))
