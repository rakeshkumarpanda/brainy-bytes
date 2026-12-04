package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"strings"
)

type Order struct {
	ID    int     `json:"id"`
	Item  string  `json:"item"`
	Price float64 `json:"price"`
}

func main() {
	var o Order
	err := json.Unmarshal([]byte(`{"id": 7, "item": "Dosa", "price": 60.5, "extra": true}`), &o)
	fmt.Printf("%+v %v\n", o, err)

	var any1 map[string]any
	json.Unmarshal([]byte(`{"n": 5, "ok": true, "list": [1, 2]}`), &any1)
	n := any1["n"].(float64)
	fmt.Println(n+1, any1["ok"], len(any1["list"].([]any)))

	err = json.Unmarshal([]byte(`{"id": "seven"}`), &o)
	var te *json.UnmarshalTypeError
	if errors.As(err, &te) {
		fmt.Println("bad field:", te.Field, "got a JSON", te.Value)
	}

	dec := json.NewDecoder(strings.NewReader(`{"id": 1, "itme": "Idli"}`))
	dec.DisallowUnknownFields()
	var strict Order
	fmt.Println(dec.Decode(&strict))
}
