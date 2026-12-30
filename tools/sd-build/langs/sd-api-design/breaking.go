//@note The fields are structs in a slice, because a map in Go has no order and the report would look different after every run. The function find looks up a field by its name.
// A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
package main

import "fmt"

type Field struct {
	name, kind string
	needed     bool // counts only for the request
}

type Contract struct{ request, answer []Field }

type Change struct {
	breaks bool
	text   string
}

func find(fields []Field, name string) (Field, bool) {
	for _, f := range fields {
		if f.name == name {
			return f, true
		}
	}
	return Field{}, false
}

func compare(before, after Contract) []Change {
	var found []Change
	for _, f := range after.request {
		old, known := find(before.request, f.name)
		if !known && f.needed {
			found = append(found, Change{true, "request: new field " + f.name + ", required"})
		} else if !known {
			found = append(found, Change{false, "request: new field " + f.name + ", optional"})
		} else if f.needed && !old.needed {
			found = append(found, Change{true, "request: " + f.name + " became required"})
		}
	}
	for _, f := range before.answer {
		now, there := find(after.answer, f.name)
		if !there {
			found = append(found, Change{true, "answer: " + f.name + " is gone"})
		} else if now.kind != f.kind {
			found = append(found, Change{true, fmt.Sprintf("answer: %s was %s, is %s", f.name, f.kind, now.kind)})
		}
	}
	for _, f := range after.answer {
		if _, known := find(before.answer, f.name); !known {
			found = append(found, Change{false, "answer: new field " + f.name})
		}
	}
	return found
}

func main() {
	before := Contract{
		request: []Field{{"cups", "int", true}, {"note", "text", false}},
		answer:  []Field{{name: "id", kind: "int"}, {name: "state", kind: "text"}, {name: "verified", kind: "bool"}},
	}
	after := Contract{
		request: []Field{{"cups", "int", true}, {"note", "text", false}, {"town", "text", true}, {"gift", "bool", false}},
		answer:  []Field{{name: "id", kind: "text"}, {name: "state", kind: "text"}, {name: "status", kind: "text"}},
	}
	build := "goes on"
	for _, change := range compare(before, after) {
		if change.breaks {
			fmt.Println("BREAKS", change.text)
			build = "stops"
		} else {
			fmt.Println("ok    ", change.text)
		}
	}
	fmt.Println("the build", build)
}
