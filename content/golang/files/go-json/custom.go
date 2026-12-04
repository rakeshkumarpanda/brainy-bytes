package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
)

type Rupees int

func (r Rupees) MarshalJSON() ([]byte, error) {
	return []byte(fmt.Sprintf(`"Rs %d.%02d"`, r/100, r%100)), nil
}

type Line struct {
	Item  string `json:"item"`
	Price Rupees `json:"price"`
}

func main() {
	enc := json.NewEncoder(os.Stdout)
	enc.Encode(Line{"Chai", 1550})

	dec := json.NewDecoder(strings.NewReader(`{"item":"A"} {"item":"B"} {"item":"C"}`))
	count := 0
	for dec.More() {
		var l Line
		if err := dec.Decode(&l); err != nil {
			break
		}
		count++
	}
	fmt.Println("decoded", count)
}
