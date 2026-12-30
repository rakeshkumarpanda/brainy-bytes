//== starter
func reach(rights map[string][]string, start string) []string {
	// your code here
	return []string{"?"}
}
//== solution
import "slices"

func reach(rights map[string][]string, start string) []string {
	seen := map[string]bool{start: true}
	todo := []string{start}
	found := []string{}
	for len(todo) > 0 {
		part := todo[0]
		todo = todo[1:]
		for _, next := range rights[part] {
			if !seen[next] {
				seen[next] = true
				todo = append(todo, next)
				found = append(found, next)
			}
		}
	}
	slices.Sort(found)
	return found
}
//== tests
reach(map[string][]string{"web": {"orders"}, "orders": {"db", "queue"}, "queue": {}, "db": {}, "salaries": {"db"}}, "web")
reach(map[string][]string{"web": {}, "orders": {"db"}, "db": {}}, "web")
reach(map[string][]string{"a": {"b"}, "b": {"c"}, "c": {"a"}}, "a")
reach(map[string][]string{"build": {"registry", "secrets"}, "secrets": {"db", "payments"}}, "build")
