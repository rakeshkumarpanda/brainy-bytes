//@note A map of Go has no order, so a message is a slice of fields here. A real project lets the compiler protoc write a struct for every message.
//@varies The unknown bytes are printed as hexadecimal numbers here, and Python prints them as text. 22 is the tag of field 4, 04 is the length, and the last four bytes are the letters of Pune.
// The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
package main

import (
	"fmt"
	"strings"
)

type field struct {
	name  string
	value any // an int or a string
}

type schema map[string]int // name -> field number

func varint(n int) []byte {
	var out []byte
	for n > 127 {
		out = append(out, byte(n&127|128)) // seven bits, and the top bit says: more follows
		n >>= 7
	}
	return append(out, byte(n))
}

// readVarint returns the number and the place after it.
func readVarint(data []byte, at int) (int, int) {
	n, shift := 0, 0
	for {
		b := int(data[at])
		n |= (b & 127) << shift
		at, shift = at+1, shift+7
		if b < 128 {
			return n, at
		}
	}
}

func encode(message []field, s schema) []byte {
	var out []byte
	for _, f := range message {
		if number, ok := f.value.(int); ok {
			out = append(out, varint(s[f.name]<<3|0)...)
			out = append(out, varint(number)...)
		} else {
			raw := f.value.(string)
			out = append(out, varint(s[f.name]<<3|2)...)
			out = append(out, varint(len(raw))...)
			out = append(out, raw...)
		}
	}
	return out
}

func decode(data []byte, s schema) (message []field, unknown []byte) {
	names := map[int]string{}
	for name, number := range s {
		names[number] = name
	}
	for at := 0; at < len(data); {
		start := at
		tag, next := readVarint(data, at)
		number, kind := tag>>3, tag&7
		length, next := readVarint(data, next)
		var value any = length
		if kind == 2 { // the number was a length, the text follows
			value = string(data[next : next+length])
			next += length
		}
		at = next
		if name, ok := names[number]; ok {
			message = append(message, field{name, value})
		} else {
			unknown = append(unknown, data[start:at]...) // not in my schema: keep the bytes as they are
		}
	}
	return message, unknown
}

func show(message []field) string {
	var parts []string
	for _, f := range message {
		parts = append(parts, fmt.Sprintf("%s: %v", f.name, f.value))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func main() {
	fmt.Printf("150 as a varint: % x\n", varint(150))
	oldSchema := schema{"id": 1, "name": 2}
	newSchema := schema{"id": 1, "full_name": 2, "city": 4} // renamed field 2, new field 4
	data := encode([]field{{"id", 150}, {"full_name", "Asha"}, {"city", "Pune"}}, newSchema)
	fmt.Printf("%d bytes: % x\n", len(data), data)
	message, unknown := decode(data, oldSchema)
	fmt.Printf("old program sees %s and keeps % x\n", show(message), unknown)
	again := append(encode(message, oldSchema), unknown...)
	message, _ = decode(again, newSchema)
	fmt.Println("passed on, the new program reads", show(message))
	message, _ = decode(encode([]field{{"id", 7}, {"name", "Bilal"}}, oldSchema), newSchema)
	fmt.Println("new program reads old data:", show(message))
	message, _ = decode(data, schema{"id": 1, "phone": 2}) // somebody gives number 2 to another field
	fmt.Println("number 2 used again:", show(message))
}
