//== starter
func replay(events [][]string) []string {
	out := []string{} // an empty slice and not nil, so the result is [] when there is no refresh
	// your code here. An event is {"login", token} or {"refresh", old, fresh}
	return append(out, "?")
}
//== solution
func replay(events [][]string) []string {
	out := []string{}             // an empty slice and not nil, so the result is [] when there is no refresh
	family := map[string]string{} // token -> the login it goes back to
	used, dead := map[string]bool{}, map[string]bool{}
	for _, event := range events {
		old := event[1]
		first, known := family[old]
		switch {
		case event[0] == "login":
			family[old] = old
		case !known:
			out = append(out, "unknown")
		case dead[first]:
			out = append(out, "dead")
		case used[old]:
			dead[first] = true
			out = append(out, "reuse")
		default:
			used[old] = true
			family[event[2]] = first
			out = append(out, "ok")
		}
	}
	return out
}
//== tests
replay([][]string{{"login", "a"}, {"refresh", "a", "b"}, {"refresh", "b", "c"}})
replay([][]string{{"login", "a"}, {"refresh", "a", "b"}, {"refresh", "a", "x"}, {"refresh", "b", "c"}})
replay([][]string{{"login", "a"}, {"login", "k"}, {"refresh", "a", "b"}, {"refresh", "a", "x"}, {"refresh", "k", "l"}, {"refresh", "x", "y"}})
replay([][]string{{"refresh", "z", "q"}})
replay([][]string{})
