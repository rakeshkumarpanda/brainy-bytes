package main

import "fmt"

func main() {
	var name string
	var age int
	fmt.Print("What is your name? ")
	fmt.Scanln(&name)
	fmt.Print("How old are you? ")
	fmt.Scanln(&age)
	fmt.Println("Hello, " + name + "!")
	fmt.Println("In 5 years you will be", age+5)
	if age >= 13 {
		fmt.Println("You are a teenager or older.")
	} else {
		fmt.Println("You are a kid. Have fun!")
	}
}
