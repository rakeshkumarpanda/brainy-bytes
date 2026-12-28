//== starter
// both puts the two results of trip into one list, so that the tests can print them.
func both(state string, refused int) []any { return []any{state, refused} }

func trip(messages ...string) (state string, refused int) {
	state = "asked"
	// your code here
	return state, refused
}
//== solution
// both puts the two results of trip into one list, so that the tests can print them.
func both(state string, refused int) []any { return []any{state, refused} }

var steps = map[string]map[string]string{
	"asked":    {"offer": "offered", "cancel": "cancelled"},
	"offered":  {"accept": "accepted", "decline": "asked", "timeout": "asked", "cancel": "cancelled"},
	"accepted": {"arrive": "waiting", "cancel": "cancelled"},
	"waiting":  {"start": "driving", "cancel": "cancelled"},
	"driving":  {"finish": "finished"},
}

func trip(messages ...string) (state string, refused int) {
	state = "asked"
	for _, message := range messages {
		if next, ok := steps[state][message]; ok {
			state = next
		} else {
			refused++
		}
	}
	return state, refused
}
//== tests
both(trip("offer", "accept", "arrive", "start", "finish"))
both(trip("offer", "cancel", "accept"))
both(trip("offer", "timeout", "accept", "offer", "accept", "accept"))
both(trip("offer", "accept", "arrive", "start", "cancel"))
