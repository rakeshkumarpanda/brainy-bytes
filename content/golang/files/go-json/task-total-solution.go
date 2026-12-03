package main

import (
	"encoding/json"
	"fmt"
)

type Line struct {
	Item  string
	Price int
	Qty   int
}

type Order struct {
	Lines []Line
}

func main() {
	data := `{"lines":[{"item":"tea","price":15,"qty":3},{"item":"cake","price":50,"qty":1}]}`
	var o Order
	if err := json.Unmarshal([]byte(data), &o); err != nil {
		fmt.Println(err)
		return
	}
	total := 0
	for _, l := range o.Lines {
		total += l.Price * l.Qty
	}
	fmt.Println("total:", total)
}
