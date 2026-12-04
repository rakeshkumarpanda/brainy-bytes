package main

import "fmt"

func statusFor(event string) int {
	switch event {
	case "created":
		return 201
	case "bad json":
		return 400
	case "rule broken":
		return 422
	case "missing":
		return 404
	}
	return 200
}

func main() {
	fmt.Println(statusFor("created"), statusFor("bad json"), statusFor("rule broken"), statusFor("missing"))
}
