//== starter
type event struct {
	minute    int
	kind, who string
}

func seats(events []event, length int) []bool {
	// your code here
	return []bool{}
}
//== solution
type event struct {
	minute    int
	kind, who string
}

func seats(events []event, length int) []bool {
	state, holder, until := "free", "", 0
	answers := []bool{}
	for _, e := range events {
		ok := false
		if e.kind == "hold" && (state == "free" || state == "held" && e.minute >= until) {
			state, holder, until, ok = "held", e.who, e.minute+length, true
		} else if e.kind == "pay" && state == "held" && holder == e.who && e.minute < until {
			state, ok = "sold", true
		}
		answers = append(answers, ok)
	}
	return answers
}
//== tests
seats([]event{{0, "hold", "A"}, {5, "hold", "B"}, {8, "pay", "A"}, {20, "hold", "B"}}, 10)
seats([]event{{0, "hold", "A"}, {10, "hold", "B"}, {12, "pay", "A"}, {13, "pay", "B"}}, 10)
seats([]event{{0, "hold", "A"}, {12, "pay", "A"}}, 10)
seats([]event{}, 10)
