package main

import "fmt"

func statusFor(event string) int {
	return 200
}

func main() {
	fmt.Println(statusFor("created"), statusFor("bad json"), statusFor("rule broken"), statusFor("missing"))
}
