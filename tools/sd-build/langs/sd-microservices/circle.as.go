//== starter
func circle(uses map[string][]string) []string {
	// A module that is not in uses gives an empty list. A map has no order, so sort the result.
	return []string{"your code here"}
}
//== solution
import "sort"

func circle(uses map[string][]string) []string {
	reach := func(start string) map[string]bool {
		seen := map[string]bool{}
		todo := append([]string{}, uses[start]...)
		for len(todo) > 0 {
			m := todo[len(todo)-1]
			todo = todo[:len(todo)-1]
			if !seen[m] {
				seen[m] = true
				todo = append(todo, uses[m]...)
			}
		}
		return seen
	}
	found := []string{}
	for m := range uses {
		if reach(m)[m] {
			found = append(found, m)
		}
	}
	sort.Strings(found)
	return found
}
//== tests
circle(map[string][]string{"orders": {"catalogue"}, "payment": {"orders"}, "catalogue": {}})
circle(map[string][]string{"orders": {"payment"}, "payment": {"orders"}, "reports": {"orders"}})
circle(map[string][]string{"a": {"b"}, "b": {"c"}, "c": {"a"}, "d": {"d"}})
circle(map[string][]string{"a": {"x"}})
