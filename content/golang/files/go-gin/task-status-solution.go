package main

import (
	"encoding/json"
	"fmt"
)

func statusFor(body string) int {
	var in struct {
		Name string `json:"name"`
	}
	if err := json.Unmarshal([]byte(body), &in); err != nil {
		return 400
	}
	if len(in.Name) < 2 {
		return 422
	}
	return 201
}

func main() {
	fmt.Println(statusFor(`{"name":"Asha"}`), statusFor(`{"name":`), statusFor(`{"name":"A"}`), statusFor(`{}`))
	_ = json.Unmarshal
}
