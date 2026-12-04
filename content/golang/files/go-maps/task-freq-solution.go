package main

import "fmt"

func main() {
	word := "banana"
	count := map[rune]int{}
	for _, r := range word {
		count[r]++
	}
	fmt.Println(count['a'], count['b'], count['n'])
}
