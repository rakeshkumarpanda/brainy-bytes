//== starter
type contract struct {
	request map[string]bool   // field name -> is it required?
	answer  map[string]string // field name -> its type
}

func breaks(before, after contract) []string {
	bad := []string{} // an empty slice and not nil, so the result is [] when nothing breaks
	// your code here
	return append(bad, "?")
}
//== solution
import "slices"

type contract struct {
	request map[string]bool   // field name -> is it required?
	answer  map[string]string // field name -> its type
}

func breaks(before, after contract) []string {
	bad := []string{} // an empty slice and not nil, so the result is [] when nothing breaks
	for field, needed := range after.request {
		if needed && !before.request[field] { // a field that is not in the map counts as false
			bad = append(bad, field)
		}
	}
	for field, kind := range before.answer {
		if after.answer[field] != kind {
			bad = append(bad, field)
		}
	}
	slices.Sort(bad)
	return slices.Compact(bad) // each name once
}
//== tests
breaks(contract{map[string]bool{"a": true}, map[string]string{"x": "int"}}, contract{map[string]bool{"a": true}, map[string]string{"x": "int", "y": "int"}})
breaks(contract{map[string]bool{"a": true}, map[string]string{"x": "int"}}, contract{map[string]bool{"a": true, "b": true, "c": false}, map[string]string{"x": "text"}})
breaks(contract{map[string]bool{"a": false}, map[string]string{"x": "int", "z": "int"}}, contract{map[string]bool{"a": true}, map[string]string{"x": "int"}})
breaks(contract{map[string]bool{"a": true}, nil}, contract{nil, nil})
breaks(contract{nil, map[string]string{"n": "int"}}, contract{map[string]bool{"n": true}, nil})
