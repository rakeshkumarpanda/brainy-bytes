//== starter
type step struct {
	name  string
	ok    bool
	tries int // 0 means that there is no undo
}

func saga(steps []step) []string {
	calls := []string{}
	// your code here
	return calls
}
//== solution
type step struct {
	name  string
	ok    bool
	tries int // 0 means that there is no undo
}

func saga(steps []step) []string {
	calls := []string{}
	for i, s := range steps {
		calls = append(calls, "do "+s.name)
		if s.ok {
			continue
		}
		for i--; i >= 0; i-- {
			old := steps[i]
			if old.tries == 0 {
				calls = append(calls, "person "+old.name)
			}
			for range old.tries {
				calls = append(calls, "undo "+old.name)
			}
		}
		return calls
	}
	return calls
}
//== tests
saga([]step{{"flight", true, 1}, {"hotel", true, 1}})
saga([]step{{"flight", true, 1}, {"hotel", true, 2}, {"car", false, 1}})
saga([]step{{"mail", true, 0}, {"car", false, 1}})
saga([]step{{"flight", false, 3}, {"hotel", true, 1}})
saga(nil)
saga([]step{{"a", true, 1}, {"b", true, 0}, {"c", true, 1}, {"d", false, 0}})
