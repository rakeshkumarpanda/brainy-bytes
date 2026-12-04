package main

import "fmt"

type Handler func(path string) string

func Logger(next Handler) Handler {
	return func(path string) string {
		fmt.Println("log: start", path)
		res := next(path)
		fmt.Println("log: done", res)
		return res
	}
}

func Auth(token string, next Handler) Handler {
	return func(path string) string {
		if token != "secret" {
			return "401 Unauthorized"
		}
		return next(path)
	}
}

func items(path string) string {
	return "200 OK items"
}

func main() {
	good := Logger(Auth("secret", items))
	bad := Logger(Auth("guess", items))
	fmt.Println(good("/items"))
	fmt.Println(bad("/items"))
}
