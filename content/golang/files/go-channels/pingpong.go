package main

import "fmt"

func greet(names chan string, done chan bool) {
	for i := 0; i < 2; i++ {
		name := <-names
		fmt.Println("Hello,", name)
	}
	done <- true
}

func main() {
	names := make(chan string)
	done := make(chan bool)
	go greet(names, done)
	names <- "Asha"
	names <- "Ravi"
	<-done
	fmt.Println("greeter finished")
}
