//== starter
type Clock map[string]int

type Version struct {
	Clock Clock
	Value string
}

func relation(a, b Clock) string {
	// your code here
	return "equal"
}

func keep(versions []Version) []string {
	// your code here
	values := []string{}
	for _, v := range versions {
		values = append(values, v.Value)
	}
	return values
}
//== solution
type Clock map[string]int

type Version struct {
	Clock Clock
	Value string
}

// atMost says if no number of a is larger than the one of b. A name that is not in b counts as 0.
func atMost(a, b Clock) bool {
	for name, n := range a {
		if n > b[name] {
			return false
		}
	}
	return true
}

func relation(a, b Clock) string {
	less, more := atMost(a, b), atMost(b, a)
	switch {
	case less && more:
		return "equal"
	case less:
		return "before"
	case more:
		return "after"
	}
	return "concurrent"
}

func keep(versions []Version) []string {
	good := []string{}
	for i, v := range versions {
		drop := false
		for j, other := range versions {
			r := relation(v.Clock, other.Clock)
			if r == "before" || r == "equal" && j < i {
				drop = true
			}
		}
		if !drop {
			good = append(good, v.Value)
		}
	}
	return good
}
//== tests
relation(Clock{"p": 1}, Clock{"p": 2})
relation(Clock{"p": 2}, Clock{"p": 1, "l": 1})
relation(Clock{"p": 1, "l": 0}, Clock{"p": 1})
keep([]Version{{Clock{"p": 1}, "milk"}, {Clock{"p": 2}, "tea"}, {Clock{"p": 1, "l": 1}, "rice"}})
keep([]Version{{Clock{"p": 2, "l": 1}, "all"}, {Clock{"p": 2}, "tea"}, {Clock{"p": 1, "l": 1}, "rice"}})
keep([]Version{{Clock{"p": 1}, "a"}, {Clock{"p": 1}, "b"}})
