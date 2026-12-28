//== starter
type field map[string]any // "type" and, if there is one, "default"
type schema map[string]field

func breaks(writer, reader schema) []string {
	// your code here
	return nil
}

func mode(old, fresh schema) string {
	// your code here
	return "NONE"
}
//== solution
import "sort"

type field map[string]any // "type" and, if there is one, "default"
type schema map[string]field

func breaks(writer, reader schema) []string {
	var bad []string
	for name, f := range reader {
		known, ok := writer[name]
		_, hasDefault := f["default"] // true also if the default is nil
		if !ok && !hasDefault || ok && known["type"] != f["type"] {
			bad = append(bad, name)
		}
	}
	sort.Strings(bad)
	return bad
}

func mode(old, fresh schema) string {
	backward := len(breaks(old, fresh)) == 0
	forward := len(breaks(fresh, old)) == 0
	switch {
	case backward && forward:
		return "FULL"
	case backward:
		return "BACKWARD"
	case forward:
		return "FORWARD"
	}
	return "NONE"
}
//== tests
breaks(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "city": {"type": "string"}, "age": {"type": "int"}})
breaks(schema{"id": {"type": "int"}}, schema{"id": {"type": "string"}, "city": {"type": "string", "default": nil}})
mode(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "city": {"type": "string", "default": ""}})
mode(schema{"id": {"type": "int"}, "mail": {"type": "string"}}, schema{"id": {"type": "int"}})
mode(schema{"id": {"type": "int"}}, schema{"id": {"type": "int"}, "mail": {"type": "string"}})
mode(schema{"name": {"type": "string"}}, schema{"full_name": {"type": "string"}})
