package main

import (
	"fmt"
	"strings"
)

func match(pattern, path string) bool {
	return pattern == path
}

func main() {
	fmt.Println(match("/users/:id", "/users/42"), match("/users/:id/orders", "/users/7/orders"),
		match("/users/:id", "/users/42/orders"), match("/users/:id", "/users/"))
	_ = strings.Split
}
