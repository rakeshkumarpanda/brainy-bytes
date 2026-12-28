//== starter
type version struct {
	seen  []string
	value string
}

func survivors(versions []version) []string {
	// your code here. Import "slices" at the top for slices.Contains and slices.Sort
	return []string{"?"}
}
//== solution
import "slices"

type version struct {
	seen  []string
	value string
}

// inside says whether other has seen everything that v has seen.
func inside(v, other version) bool {
	for _, name := range v.seen {
		if !slices.Contains(other.seen, name) {
			return false
		}
	}
	return true
}

func survivors(versions []version) []string {
	values := []string{}
	for i, v := range versions {
		keep := true
		for j, other := range versions {
			more := len(other.seen) > len(v.seen)
			twin := len(other.seen) == len(v.seen) && j < i // the same version came before
			if inside(v, other) && (more || twin) {
				keep = false
			}
		}
		if keep {
			values = append(values, v.value)
		}
	}
	slices.Sort(values)
	return values
}
//== tests
survivors([]version{{[]string{"C1"}, "tea"}, {[]string{"C1", "C2"}, "tea milk"}, {[]string{"C1", "C3"}, "tea salt"}})
survivors([]version{{[]string{"C1", "C2"}, "tea milk"}, {[]string{"C1", "C2", "C3", "C4"}, "all"}, {[]string{"C3", "C1"}, "tea salt"}})
survivors([]version{{[]string{"A1"}, "x"}, {[]string{"A1"}, "x"}})
survivors([]version{{[]string{"A1"}, "x"}, {[]string{"B1"}, "a"}})
survivors([]version{})
