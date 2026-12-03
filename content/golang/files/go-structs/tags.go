package main

import (
	"encoding/json"
	"fmt"
	"unsafe"
)

type Product struct {
	ID    int     `json:"id"`
	Name  string  `json:"name"`
	Price float64 `json:"price,omitempty"`
	stock int
}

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
	b, _ := json.Marshal(Product{ID: 1, Name: "Pen", stock: 9})
	fmt.Println(string(b))
	fmt.Println(unsafe.Sizeof(Loose{}), unsafe.Sizeof(Tight{}))
}
