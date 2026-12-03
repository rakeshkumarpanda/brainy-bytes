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
	_ = data
	_ = json.Unmarshal
	fmt.Println("total:", len(o.Lines))
}
