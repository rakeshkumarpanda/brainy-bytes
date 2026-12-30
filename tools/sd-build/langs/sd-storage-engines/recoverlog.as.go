//== starter
// kind is "set", "commit" or "damaged". Only a set has a page and a value.
type entry struct {
	kind  string
	tx    int
	page  string
	value int
}

func recoverPages(disk map[string]int, log []entry) map[string]int {
	// your code here. The name recover is taken by Go itself
	return nil
}
//== solution
// kind is "set", "commit" or "damaged". Only a set has a page and a value.
type entry struct {
	kind  string
	tx    int
	page  string
	value int
}

func recoverPages(disk map[string]int, log []entry) map[string]int {
	done := map[int]bool{}
	for i, e := range log {
		if e.kind == "damaged" {
			log = log[:i] // nothing after a damaged entry can be trusted
			break
		}
		if e.kind == "commit" {
			done[e.tx] = true
		}
	}
	pages := map[string]int{}
	for page, value := range disk {
		pages[page] = value
	}
	for _, e := range log {
		if e.kind == "set" && done[e.tx] {
			pages[e.page] = e.value
		}
	}
	return pages
}
//== tests
recoverPages(map[string]int{"a": 5, "b": 3}, []entry{{"set", 1, "a", 4}, {"set", 1, "b", 4}, {kind: "commit", tx: 1}})
recoverPages(map[string]int{"a": 4, "b": 3}, []entry{{"set", 1, "a", 4}, {"set", 1, "b", 4}, {kind: "commit", tx: 1}, {"set", 2, "a", 1}})
recoverPages(map[string]int{"a": 5}, []entry{{"set", 1, "a", 4}, {kind: "damaged"}})
recoverPages(map[string]int{"a": 0}, []entry{{"set", 1, "a", 7}, {"set", 2, "a", 9}, {kind: "commit", tx: 2}, {kind: "commit", tx: 1}})
recoverPages(map[string]int{"a": 5}, []entry{{"set", 1, "a", 4}, {kind: "damaged"}, {kind: "commit", tx: 1}})
