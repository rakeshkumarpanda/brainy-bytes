//== starter
// all puts the three results of run into one list, so that the tests can print them.
func all(calls []string, journal map[int]string, end string) []any { return []any{calls, journal, end} }

// run goes through the program. crash is 0 when the worker does not die.
func run(program []string, journal map[int]string, crash int) (calls []string, notes map[int]string, end string) {
	// your code here
	return []string{}, journal, "done"
}
//== solution
import "maps"

// all puts the three results of run into one list, so that the tests can print them.
func all(calls []string, journal map[int]string, end string) []any { return []any{calls, journal, end} }

// run goes through the program. crash is 0 when the worker does not die.
func run(program []string, journal map[int]string, crash int) (calls []string, notes map[int]string, end string) {
	calls, notes = []string{}, maps.Clone(journal)
	for i, name := range program {
		nr := i + 1
		if old, known := notes[nr]; known {
			if old != name {
				return calls, notes, "mismatch"
			}
			continue
		}
		calls = append(calls, name)
		if nr == crash {
			return calls, notes, "dead"
		}
		notes[nr] = name
	}
	return calls, notes, "done"
}
//== tests
all(run([]string{"a", "b"}, map[int]string{}, 0))
all(run([]string{"a", "b", "c"}, map[int]string{}, 2))
all(run([]string{"a", "b", "c"}, map[int]string{1: "a"}, 0))
all(run([]string{"x", "a", "b"}, map[int]string{1: "a"}, 0))
all(run([]string{"a", "b"}, map[int]string{1: "a", 2: "b"}, 1))
