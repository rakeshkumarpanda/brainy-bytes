//== starter
type message struct {
	writer string
	number int
	seen   map[string]int
}

type pair [2]any // writer and number, for example pair{"asha", 1}

func deliver(messages []message) []pair {
	out := []pair{}
	// your code here
	for _, m := range messages {
		out = append(out, pair{m.writer, m.number})
	}
	return out
}
//== solution
import "slices"

type message struct {
	writer string
	number int
	seen   map[string]int
}

type pair [2]any // writer and number, for example pair{"asha", 1}

func deliver(messages []message) []pair {
	out := []pair{}
	shown := map[string]int{} // writer -> the last number that was shown
	var waiting []message
	free := func(m message) bool {
		if m.number != shown[m.writer]+1 {
			return false
		}
		for writer, n := range m.seen {
			if shown[writer] < n {
				return false
			}
		}
		return true
	}
	for _, m := range messages {
		waiting = append(waiting, m)
		for { // one message can set free several others
			at := slices.IndexFunc(waiting, free)
			if at < 0 {
				break
			}
			ready := waiting[at]
			waiting = slices.Delete(waiting, at, at+1)
			shown[ready.writer] = ready.number
			out = append(out, pair{ready.writer, ready.number})
		}
	}
	return out
}
//== tests
deliver([]message{{"asha", 1, nil}, {"bilal", 1, map[string]int{"asha": 2}}, {"asha", 2, nil}})
deliver([]message{{"asha", 2, nil}, {"chen", 1, nil}, {"asha", 1, nil}})
deliver([]message{{"asha", 1, nil}, {"asha", 1, nil}, {"asha", 2, nil}})
deliver([]message{{"c", 1, map[string]int{"b": 1}}, {"b", 1, map[string]int{"a": 1}}, {"a", 1, nil}})
deliver([]message{{"a", 2, nil}, {"b", 1, map[string]int{"a": 2}}})
