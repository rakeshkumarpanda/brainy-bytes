package main

import "fmt"

func varint(v uint64) []byte {
	var out []byte
	for v >= 0x80 {
		out = append(out, byte(v&0x7f)|0x80)
		v >>= 7
	}
	return append(out, byte(v))
}

func field(num int, v uint64) []byte {
	tag := uint64(num<<3 | 0)
	return append(varint(tag), varint(v)...)
}

func main() {
	fmt.Printf("% x\n", field(1, 150))
	fmt.Printf("% x\n", field(1, 42))
	fmt.Printf("% x\n", field(2, 70000))
	json := `{"id":150}`
	fmt.Println(len(field(1, 150)), "bytes versus", len(json), "bytes of JSON")
}
