//== starter
type event struct {
	second int
	id     string
	kind   string
}

// off is a set: off["ad"] is true if the kind "ad" is switched off.
func sounds(events []event, off map[string]bool, limit int) []string {
	// your code here
	return []string{}
}
//== solution
type event struct {
	second int
	id     string
	kind   string
}

// off is a set: off["ad"] is true if the kind "ad" is switched off.
func sounds(events []event, off map[string]bool, limit int) []string {
	seen := map[string]bool{}
	counted := []int{} // the seconds of the sounds that count, the oldest one first
	out := []string{}
	for _, e := range events {
		if seen[e.id] || off[e.kind] {
			continue
		}
		seen[e.id] = true
		if e.kind == "order" {
			out = append(out, e.id)
			continue
		}
		for len(counted) > 0 && counted[0] <= e.second-3600 {
			counted = counted[1:]
		}
		if len(counted) < limit {
			counted = append(counted, e.second)
			out = append(out, e.id)
		}
	}
	return out
}
//== tests
sounds([]event{{0, "a", "comment"}, {5, "a", "comment"}, {9, "b", "ad"}}, map[string]bool{"ad": true}, 2)
sounds([]event{{0, "a", "reply"}, {10, "b", "reply"}, {20, "c", "order"}, {30, "d", "reply"}}, nil, 2)
sounds([]event{{0, "a", "reply"}, {3600, "b", "reply"}}, nil, 1)
sounds([]event{{0, "a", "reply"}, {3599, "b", "reply"}, {3601, "c", "reply"}}, nil, 1)
