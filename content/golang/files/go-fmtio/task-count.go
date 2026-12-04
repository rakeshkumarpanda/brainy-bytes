package main

import (
	"bufio"
	"fmt"
	"strings"
)

func main() {
	text := "go is fun\nand go is fast"
	sc := bufio.NewScanner(strings.NewReader(text))
	_ = sc
	fmt.Println("words: 0")
}
