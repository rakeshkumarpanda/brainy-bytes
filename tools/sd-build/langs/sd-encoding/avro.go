//@note A map of Go has no order, so the function show prints the fields in the order of the reader's schema. A read that fails returns an error value.
//@varies The invisible character with the number 8 is printed as \b here, and Python prints it as \x08.
// A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
package main

import (
	"fmt"
	"log"
	"strings"
)

type field struct {
	name, kind string
	standard   any // the default, nil if there is none
}

type schema []field
type message map[string]any

func number(n int) []byte { // zigzag, then seven bits at a time
	if n >= 0 {
		n = n << 1
	} else {
		n = -n<<1 - 1
	}
	var out []byte
	for n > 127 {
		out = append(out, byte(n&127|128))
		n >>= 7
	}
	return append(out, byte(n))
}

// readNumber returns the number and the place after it.
func readNumber(data []byte, at int) (int, int) {
	n, shift := 0, 0
	for {
		b := int(data[at])
		n |= (b & 127) << shift
		at, shift = at+1, shift+7
		if b < 128 {
			if n%2 == 0 {
				return n >> 1, at
			}
			return -((n + 1) >> 1), at
		}
	}
}

func write(m message, s schema) []byte {
	var out []byte
	for _, f := range s { // the order of the schema is the order of the bytes
		switch value := m[f.name].(type) {
		case int:
			out = append(out, number(value)...)
		case string:
			out = append(out, number(len(value))...)
			out = append(out, value...)
		}
	}
	return out
}

func read(data []byte, writer, reader schema) (message, error) {
	found, at := message{}, 0
	for _, f := range writer { // walk through the bytes with the writer's schema
		value, next := readNumber(data, at)
		at = next
		if f.kind == "string" {
			at += value
			found[f.name] = strings.ToValidUTF8(string(data[next:at]), "\uFFFD")
		} else {
			found[f.name] = value
		}
	}
	result := message{}
	for _, f := range reader { // then answer in the shape that the reader expects
		if value, ok := found[f.name]; ok {
			result[f.name] = value
		} else if f.standard != nil {
			result[f.name] = f.standard
		} else {
			return nil, fmt.Errorf("no value and no default for %s", f.name)
		}
	}
	return result, nil
}

func show(data []byte, writer, reader schema) string {
	m, err := read(data, writer, reader)
	if err != nil {
		log.Fatal(err)
	}
	var parts []string
	for _, f := range reader {
		if text, ok := m[f.name].(string); ok {
			parts = append(parts, fmt.Sprintf("%s: %q", f.name, text)) // %q shows invisible characters
		} else {
			parts = append(parts, fmt.Sprintf("%s: %v", f.name, m[f.name]))
		}
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func main() {
	spec := schema{{"a", "int", nil}, {"b", "string", nil}}
	fmt.Printf("spec example: % x\n", write(message{"a": 27, "b": "foo"}, spec))
	id, name := field{"id", "int", nil}, field{"name", "string", nil}
	v1 := schema{id, name}
	v2 := schema{id, name, {"city", "string", "unknown"}}
	v3 := schema{name, id, {"age", "int", nil}}
	oldData := write(message{"id": 27, "name": "Asha"}, v1)
	newData := write(message{"id": 27, "name": "Asha", "city": "Pune"}, v2)
	fmt.Println("old data, new reader:", show(oldData, v1, v2))
	fmt.Println("new data, old reader:", show(newData, v2, v1))
	if _, err := read(oldData, v1, v3); err != nil {
		fmt.Println("a new field without a default:", err)
	}
	swapped := schema{name, id}
	fmt.Println("read with the wrong schema:", show(write(message{"id": 2, "name": "Asha"}, v1), swapped, v1))
}
