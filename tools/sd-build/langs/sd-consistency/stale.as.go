//== starter
type op struct {
	kind                string // "read" or "write"
	version, start, end int
}

func violations(history []op) []int {
	bad := []int{} // an empty slice and not nil, so the result is [] when nothing is wrong
	// your code here
	return bad
}
//== solution
import "slices"

type op struct {
	kind                string // "read" or "write"
	version, start, end int
}

func violations(history []op) []int {
	bad := []int{} // an empty slice and not nil, so the result is [] when nothing is wrong
	for _, read := range history {
		if read.kind != "read" {
			continue
		}
		wrong := false
		for _, o := range history {
			tooOld := o.end < read.start && o.version > read.version
			fromFuture := o.kind == "write" && o.version == read.version && o.start > read.end
			if tooOld || fromFuture {
				wrong = true
			}
		}
		if wrong {
			bad = append(bad, read.start)
		}
	}
	slices.Sort(bad)
	return bad
}
//== tests
violations([]op{{"write", 1, 0, 6}, {"read", 1, 2, 4}, {"read", 0, 5, 8}})
violations([]op{{"write", 1, 0, 6}, {"read", 1, 2, 4}, {"read", 0, 3, 8}})
violations([]op{{"write", 1, 0, 2}, {"read", 0, 3, 4}, {"write", 2, 5, 9}, {"read", 1, 6, 7}})
violations([]op{{"read", 1, 0, 1}, {"write", 1, 2, 3}})
violations([]op{{"write", 1, 0, 2}, {"write", 2, 3, 9}, {"read", 2, 4, 5}, {"read", 1, 6, 7}, {"read", 1, 8, 10}})
