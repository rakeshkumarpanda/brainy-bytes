//== starter
type click struct {
	id                string
	happened, arrived int
}

// both puts the two results of sums into one list, so that the tests can print them.
func both(live, late map[int]int) []any { return []any{live, late} }

func sums(clicks []click, wait int) (live, late map[int]int) {
	// your code here. The keys are minutes, the values are clicks
	return map[int]int{99: 0}, map[int]int{}
}
//== solution
type click struct {
	id                string
	happened, arrived int
}

// both puts the two results of sums into one list, so that the tests can print them.
func both(live, late map[int]int) []any { return []any{live, late} }

func sums(clicks []click, wait int) (live, late map[int]int) {
	live, late = map[int]int{}, map[int]int{}
	seen := map[string]bool{}
	for _, c := range clicks {
		if seen[c.id] {
			continue
		}
		seen[c.id] = true
		minute := c.happened / 60
		if c.arrived <= (minute+1)*60+wait {
			live[minute]++
		} else {
			late[minute]++
		}
	}
	return live, late
}
//== tests
both(sums([]click{{"a", 5, 7}, {"b", 50, 66}, {"b", 50, 68}, {"c", 62, 63}, {"d", 58, 95}}, 10))
both(sums([]click{{"a", 59, 70}, {"b", 59, 71}}, 10))
both(sums([]click{{"a", 1, 200}, {"a", 1, 201}}, 0))
both(sums([]click{}, 10))
