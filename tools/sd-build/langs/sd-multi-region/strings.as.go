//== starter
func brokenSteps(steps []string, needs map[string][]string, dead map[string]bool) []string {
	// your code here
	return nil
}
//== solution
func brokenSteps(steps []string, needs map[string][]string, dead map[string]bool) []string {
	broken := []string{} // not nil, so that an empty result is printed as []
	for _, step := range steps {
		if hit(step, needs, dead) {
			broken = append(broken, step)
		}
	}
	return broken
}

func hit(name string, needs map[string][]string, dead map[string]bool) bool {
	seen, todo := map[string]bool{}, []string{name}
	for len(todo) > 0 {
		x := todo[0]
		todo = todo[1:]
		if dead[x] {
			return true
		}
		if !seen[x] {
			seen[x] = true
			todo = append(todo, needs[x]...)
		}
	}
	return false
}
//== tests
brokenSteps([]string{"login", "promote", "dns"}, map[string][]string{"login": {"idp"}, "idp": {"db-a"}, "dns": {"control"}}, map[string]bool{"db-a": true})
brokenSteps([]string{"login", "promote", "dns"}, map[string][]string{"login": {"idp"}, "idp": {"db-a"}, "dns": {"control"}}, map[string]bool{"db-a": true, "control": true})
brokenSteps([]string{"a"}, map[string][]string{"a": {"b"}, "b": {"a"}}, map[string]bool{"c": true})
brokenSteps([]string{"a", "b"}, nil, map[string]bool{"b": true})
