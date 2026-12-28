//== starter
// A visit holds two values: the second and the site.
type visit [2]any

func visits(pages []string, gap int) []visit {
	// your code here. visit{0, "a"} is one visit
	return []visit{{-1, "?"}}
}
//== solution
import "slices"

// A visit holds two values: the second and the site.
type visit [2]any

func visits(pages []string, gap int) []visit {
	left := slices.Clone(pages)
	out := []visit{}
	rested := map[string]int{}
	now := 0
	for len(left) > 0 {
		best, at := 0, max(now, rested[left[0]])
		for i, site := range left {
			// the second at which it could begin. Among equals the older page stays
			if start := max(now, rested[site]); start < at {
				best, at = i, start
			}
		}
		site := left[best]
		left = slices.Delete(left, best, best+1)
		out = append(out, visit{at, site})
		rested[site] = at + gap
		now = at + 1
	}
	return out
}
//== tests
visits([]string{"a", "a", "b"}, 5)
visits([]string{"a", "a", "b", "b", "c"}, 3)
visits([]string{"a", "a"}, 1)
visits([]string{}, 5)
