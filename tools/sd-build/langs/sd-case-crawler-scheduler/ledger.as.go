//== starter
type event struct {
	second       int
	what, worker string
}

// both puts the two results of ledger into one list, so that the tests can print them.
// The name is empty if nobody finished, and the tests print it as null.
func both(done string, loans int) []any {
	if done == "" {
		return []any{nil, loans}
	}
	return []any{done, loans}
}

func ledger(events []event, lease int) (done string, loans int) {
	// your code here
	return "?", 0
}
//== solution
type event struct {
	second       int
	what, worker string
}

// both puts the two results of ledger into one list, so that the tests can print them.
// The name is empty if nobody finished, and the tests print it as null.
func both(done string, loans int) []any {
	if done == "" {
		return []any{nil, loans}
	}
	return []any{done, loans}
}

func ledger(events []event, lease int) (done string, loans int) {
	holder, until := "", 0
	for _, e := range events {
		switch {
		case e.what == "take" && (holder == "" || e.second >= until):
			holder, until = e.worker, e.second+lease
			loans++
		case e.what == "finish" && e.worker == holder:
			return holder, loans // nothing changes after this
		}
	}
	return "", loans
}
//== tests
both(ledger([]event{{0, "take", "A"}, {70, "take", "B"}, {90, "finish", "B"}, {95, "finish", "A"}}, 60))
both(ledger([]event{{0, "take", "A"}, {30, "take", "B"}, {50, "finish", "A"}}, 60))
both(ledger([]event{{0, "take", "A"}, {60, "take", "B"}, {61, "finish", "A"}}, 60))
both(ledger([]event{{0, "take", "A"}, {80, "finish", "A"}}, 60))
