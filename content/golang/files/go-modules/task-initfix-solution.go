package main

import "fmt"

var name string

func init() {
	name = "Asha"
	fmt.Println("name is", name)
}

func main() {
	fmt.Println("Hello,", name)
}
