//== starter
type Server struct {
	Name  string
	LSN   int
	LagMs int
}

type Event struct {
	Kind string // "write" or "read"
	LSN  int    // only used by a write
}

func choose(marker int, copies []Server, primary Server) string {
	// your code here
	return primary.Name
}

func session(events []Event, copies []Server, primary Server) []string {
	// your code here
	return nil
}
//== solution
type Server struct {
	Name  string
	LSN   int
	LagMs int
}

type Event struct {
	Kind string // "write" or "read"
	LSN  int    // only used by a write
}

func choose(marker int, copies []Server, primary Server) string {
	best, found := primary, false
	for _, c := range copies {
		if c.LSN >= marker && (!found || c.LagMs < best.LagMs) {
			best, found = c, true
		}
	}
	return best.Name
}

func session(events []Event, copies []Server, primary Server) []string {
	position := map[string]int{primary.Name: primary.LSN}
	for _, c := range copies {
		position[c.Name] = c.LSN
	}
	marker := 0
	var answers []string
	for _, event := range events {
		if event.Kind == "write" {
			marker = max(marker, event.LSN)
			continue
		}
		name := choose(marker, copies, primary)
		marker = max(marker, position[name])
		answers = append(answers, name)
	}
	return answers
}
//== tests
choose(100, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
choose(125, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
choose(0, []Server{{"a", 90, 5}, {"b", 120, 5}}, Server{"p", 130, 2})
session([]Event{{Kind: "read"}, {"write", 110}, {Kind: "read"}, {"write", 130}, {Kind: "read"}}, []Server{{"a", 90, 1}, {"b", 120, 5}}, Server{"p", 130, 2})
session([]Event{{"write", 100}, {Kind: "read"}, {Kind: "read"}}, []Server{{"a", 99, 1}, {"b", 120, 9}, {"c", 100, 9}}, Server{"p", 130, 2})
