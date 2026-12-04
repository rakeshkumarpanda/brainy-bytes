package main

import "fmt"

func target(live, gogc int) int {
	return live + live*gogc/100
}

func main() {
	fmt.Println(target(50, 100), target(50, 200), target(50, 50))
}
