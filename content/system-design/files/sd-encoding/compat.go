// 3.4 Encoding and schema evolution
// Program "compat" in Go, from the Brainy Bytes System Design subject.
// Run it with go run compat.go.

// Which programs must be updated first? We try every pair of writer and reader.
package main

import "fmt"

type field struct {
	kind       string
	hasDefault bool
}

type schema map[string]field

// problem says why the reader cannot use the data of the writer, or "" if it can.
func problem(writer, reader schema) string {
	for name, wanted := range reader {
		written, ok := writer[name]
		if !ok && !wanted.hasDefault {
			return name + " is missing and has no default"
		}
		if ok && written.kind != wanted.kind {
			return name + " was " + written.kind + ", now " + wanted.kind
		}
	}
	return ""
}

func main() {
	number, text := field{"int", false}, field{"string", false}
	v1 := schema{"id": number, "email": text}
	changes := []struct {
		name string
		v2   schema
	}{
		{"add city with a default", schema{"id": number, "email": text, "city": {"string", true}}},
		{"add city without a default", schema{"id": number, "email": text, "city": text}},
		{"remove email", schema{"id": number}},
		{"rename email to mail", schema{"id": number, "mail": text}},
		{"change id to a string", schema{"id": text, "email": text}},
	}
	for _, change := range changes {
		backward := problem(v1, change.v2) == "" // new reader, old data
		forward := problem(change.v2, v1) == ""  // old reader, new data
		name, first := "none", "needs a plan"
		switch {
		case backward && forward:
			name, first = "full", "any order"
		case backward:
			name, first = "backward", "readers first"
		case forward:
			name, first = "forward", "writers first"
		}
		fmt.Printf("%-27s %-9s %s\n", change.name, name, first)
	}
}
