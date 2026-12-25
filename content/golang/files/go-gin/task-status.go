package main

import (
	"encoding/json"
	"fmt"
)

func statusFor(body string) int {
	return 201
}

func main() {
	fmt.Println(statusFor(`{"name":"Asha"}`), statusFor(`{"name":`), statusFor(`{"name":"A"}`), statusFor(`{}`))
	_ = json.Unmarshal
}
