//== starter
type Scan struct {
	EventID   string
	ScannedAt int
	Status    string
}

// The result is a list of two values, the number of scans and the status, such as []any{3, "done"}.
func state(scans []Scan) []any {
	// your code here. For an empty list return []any{0, nil}
	return []any{-1, nil}
}
//== solution
type Scan struct {
	EventID   string
	ScannedAt int
	Status    string
}

// The result is a list of two values, the number of scans and the status, such as []any{3, "done"}.
func state(scans []Scan) []any {
	if len(scans) == 0 {
		return []any{0, nil}
	}
	seen := map[string]bool{}
	latest := scans[0]
	for _, scan := range scans {
		seen[scan.EventID] = true // a map keeps every id once
		if scan.ScannedAt > latest.ScannedAt {
			latest = scan
		}
	}
	return []any{len(seen), latest.Status}
}
//== tests
state([]Scan{{"a", 1, "in"}, {"b", 5, "done"}, {"c", 3, "moving"}})
state([]Scan{{"a", 1, "in"}, {"a", 1, "in"}})
state([]Scan{})
state([]Scan{{"z", 9, "done"}, {"y", 2, "in"}, {"z", 9, "done"}})
