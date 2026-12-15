package main

import (
	"fmt"
	"unsafe"
)

type Loose struct {
	A bool
	B int64
	C bool
}

type Tight struct {
	B int64
	A bool
	C bool
}

func main() {
	fmt.Println("Loose:", unsafe.Sizeof(Loose{}), "bytes, Tight:", unsafe.Sizeof(Tight{}), "bytes")
	fmt.Println("offset of B in Loose:", unsafe.Offsetof(Loose{}.B), " align of int64:", unsafe.Alignof(int64(0)))

	// Zero copy: look at the bytes of a string without copying them (Go 1.20)
	s := "namaste"
	b := unsafe.Slice(unsafe.StringData(s), len(s))
	fmt.Println(b[:4], len(b))

	// And the other way: a string view of a byte slice, valid only while the bytes never change
	raw := []byte("chai")
	view := unsafe.String(unsafe.SliceData(raw), len(raw))
	fmt.Println(view)

	// The safe copy, which is what you should normally write
	safe := string(raw)
	raw[0] = 'C'
	fmt.Println(view, safe)
}
