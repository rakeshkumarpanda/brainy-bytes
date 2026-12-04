package main

import (
	"fmt"
	"unicode/utf8"
)

func main() {
	s := "Go café 世"
	fmt.Println(len(s), utf8.RuneCountInString(s))
	fmt.Println(s[0], string(s[0]))

	for i, r := range s {
		fmt.Printf("%d:%c ", i, r)
	}
	fmt.Println()

	rs := []rune(s)
	fmt.Println(len(rs), string(rs[len(rs)-1]))
}
