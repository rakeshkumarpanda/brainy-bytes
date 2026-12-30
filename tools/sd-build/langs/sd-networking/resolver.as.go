//== starter
type lookup struct {
	second int
	name   string
}

func upstreamQueries(lookups []lookup, ttl int) int {
	// your code here
	return -1
}
//== solution
type lookup struct {
	second int
	name   string
}

func upstreamQueries(lookups []lookup, ttl int) int {
	expires := map[string]int{}
	count := 0
	for _, look := range lookups {
		if until, ok := expires[look.name]; ok && look.second < until {
			continue
		}
		expires[look.name] = look.second + ttl
		count++
	}
	return count
}
//== tests
upstreamQueries([]lookup{{0, "a"}, {1, "a"}, {3, "b"}, {4, "a"}, {6, "a"}, {7, "b"}, {12, "a"}}, 5)
upstreamQueries([]lookup{{0, "a"}, {59, "a"}, {60, "a"}}, 60)
upstreamQueries([]lookup{}, 30)
upstreamQueries([]lookup{{0, "x"}, {0, "y"}, {0, "x"}}, 1)
