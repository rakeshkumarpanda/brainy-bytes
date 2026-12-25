package main

import (
	"fmt"

	"github.com/gin-gonic/gin"
)

func try(name string, paths ...string) {
	defer func() {
		if err := recover(); err != nil {
			fmt.Printf("%s\n  panic: %v\n", name, err)
		}
	}()
	r := gin.New()
	for _, p := range paths {
		r.GET(p, func(c *gin.Context) {})
	}
	fmt.Printf("%s\n  accepted\n", name)
}

func main() {
	try("a static name beside a parameter", "/users/:id", "/users/new")
	try("two names for one parameter", "/users/:id", "/users/:name/orders")
	try("the same route twice", "/users", "/users")
	try("a catch all in the middle", "/static/*path/info")
}
