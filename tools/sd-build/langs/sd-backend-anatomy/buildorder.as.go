//== starter
func buildOrder(needs map[string][]string) []string {
	// your code here. Return nil if there is a circle, and an empty slice if there are no parts
	return []string{"?"}
}
//== solution
import "sort"

func buildOrder(needs map[string][]string) []string {
	built := map[string]bool{} // every part, and whether it is built already
	for part, list := range needs {
		built[part] = false
		for _, need := range list {
			built[need] = false
		}
	}
	names := []string{}
	for part := range built {
		names = append(names, part)
	}
	sort.Strings(names)
	done := []string{}
	for len(done) < len(names) {
		next := ""
		for _, part := range names {
			if next == "" && !built[part] && allBuilt(needs[part], built) {
				next = part
			}
		}
		if next == "" {
			return nil
		}
		built[next] = true
		done = append(done, next)
	}
	return done
}

func allBuilt(list []string, built map[string]bool) bool {
	for _, part := range list {
		if !built[part] {
			return false
		}
	}
	return true
}
//== tests
buildOrder(map[string][]string{"service": {"repo", "clock"}, "repo": {"pool"}, "pool": {"config"}})
buildOrder(map[string][]string{"orders": {"invoices"}, "invoices": {"orders"}})
buildOrder(map[string][]string{"web": {"orders"}, "admin": {"orders"}, "orders": {}})
buildOrder(map[string][]string{})
