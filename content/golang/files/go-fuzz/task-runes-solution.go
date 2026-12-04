package main

import (
	"fmt"
	"unicode/utf8"
)

func Reverse(s string) string {
	r := []rune(s)
	for i, j := 0, len(r)-1; i < j; i, j = i+1, j-1 {
		r[i], r[j] = r[j], r[i]
	}
	return string(r)
}

func main() {
	fmt.Println(Reverse("Hello Namaste"))
	fmt.Println(utf8.ValidString(Reverse("नमस्ते")))
}
