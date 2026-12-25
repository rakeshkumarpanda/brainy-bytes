package main

import (
	"fmt"
	"strings"
)

func match(pattern, path string) bool {
	ps, xs := strings.Split(pattern, "/"), strings.Split(path, "/")
	if len(ps) != len(xs) {
		return false
	}
	for i := range ps {
		if strings.HasPrefix(ps[i], ":") {
			if xs[i] == "" {
				return false
			}
			continue
		}
		if ps[i] != xs[i] {
			return false
		}
	}
	return true
}

func main() {
	fmt.Println(match("/users/:id", "/users/42"), match("/users/:id/orders", "/users/7/orders"),
		match("/users/:id", "/users/42/orders"), match("/users/:id", "/users/"))
	_ = strings.Split
}
