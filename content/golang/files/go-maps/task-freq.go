package main

import "fmt"

func main() {
	word := "banana"
	count := map[rune]int{}
	_ = word
	fmt.Println(count['a'], count['b'], count['n'])
}
