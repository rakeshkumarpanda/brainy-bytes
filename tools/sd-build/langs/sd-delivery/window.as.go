//== starter
type event struct {
	minute int
	id     string
	rupees int
}

func total(events []event, window int) int {
	// your code here
	return 0
}
//== solution
type event struct {
	minute int
	id     string
	rupees int
}

func total(events []event, window int) int {
	counted := map[string]int{} // id -> minute in which it was counted
	result := 0
	for _, e := range events {
		if before, known := counted[e.id]; known && e.minute-before < window {
			continue
		}
		counted[e.id] = e.minute
		result += e.rupees
	}
	return result
}
//== tests
total([]event{{0, "a", 10}, {1, "a", 10}}, 5)
total([]event{{0, "a", 10}, {5, "a", 10}}, 5)
total([]event{{0, "a", 10}, {4, "a", 10}, {6, "a", 10}}, 5)
total([]event{{0, "a", 10}, {1, "b", 20}, {3, "a", 10}, {9, "b", 20}, {12, "a", 10}, {12, "c", 5}}, 10)
total([]event{{0, "a", 10}, {1, "b", 20}, {3, "a", 10}, {9, "b", 20}, {12, "a", 10}, {12, "c", 5}}, 20)
total(nil, 5)
