//== starter
// Kind is "ask" or "done".
type Event struct {
	Kind, ID string
	Tokens   int
}

func budget(limit int, events []Event) []any {
	// your code here. Return []any{passed, used, lent}
	return []any{[]string{}, 0, -1}
}
//== solution
// Kind is "ask" or "done".
type Event struct {
	Kind, ID string
	Tokens   int
}

func budget(limit int, events []Event) []any {
	loans := map[string]int{}
	passed, used, lent := []string{}, 0, 0
	for _, e := range events {
		loan, open := loans[e.ID]
		if e.Kind == "ask" {
			if used+lent+e.Tokens <= limit {
				loans[e.ID] = e.Tokens
				lent += e.Tokens
				passed = append(passed, e.ID)
			}
		} else if open {
			delete(loans, e.ID)
			lent -= loan
			used += e.Tokens
		}
	}
	return []any{passed, used, lent}
}
//== tests
budget(100, []Event{{"ask", "a", 60}, {"ask", "b", 60}, {"done", "a", 30}, {"ask", "c", 60}})
budget(100, []Event{{"ask", "a", 100}, {"done", "a", 10}, {"done", "a", 10}})
budget(50, []Event{{"ask", "a", 51}, {"done", "a", 40}})
budget(10, nil)
