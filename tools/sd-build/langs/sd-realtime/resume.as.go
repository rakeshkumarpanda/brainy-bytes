//== starter
type event struct {
	number int
	text   string
}

// resume returns a []string or the single text "load", so the type of the result is any.
func resume(memory []event, newest, last int) any {
	missed := []string{} // an empty slice and not nil, so the result is [] when nothing was missed
	// your code here
	return append(missed, "?")
}
//== solution
type event struct {
	number int
	text   string
}

// resume returns a []string or the single text "load", so the type of the result is any.
func resume(memory []event, newest, last int) any {
	missed := []string{} // an empty slice and not nil, so the result is [] when nothing was missed
	for _, e := range memory {
		if e.number > last {
			missed = append(missed, e.text)
		}
	}
	if len(missed) != newest-last { // there must be exactly this many. A client from the future gives a number below zero
		return "load"
	}
	return missed
}
//== tests
resume([]event{{4, "d"}, {5, "e"}}, 5, 3)
resume([]event{{4, "d"}, {5, "e"}}, 5, 5)
resume([]event{{4, "d"}, {5, "e"}}, 5, 2)
resume([]event{{4, "d"}, {5, "e"}}, 5, 9)
resume([]event{}, 5, 5)
resume([]event{}, 5, 4)
resume([]event{{4, "d"}, {5, "e"}}, 5, 4)
