//== starter
type state struct{ started, stuck, database, leaving bool }

func probe(kind string, s state) int {
	// your code here
	return 0
}
//== solution
type state struct{ started, stuck, database, leaving bool }

func probe(kind string, s state) int {
	ok := !s.stuck
	if kind == "ready" {
		ok = s.started && !s.stuck && !s.leaving
	}
	if ok {
		return 200
	}
	return 503
}
//== tests
probe("live", state{started: true})
probe("live", state{started: true, stuck: true, database: true})
probe("ready", state{database: true})
probe("ready", state{started: true})
probe("ready", state{started: true, database: true, leaving: true})
