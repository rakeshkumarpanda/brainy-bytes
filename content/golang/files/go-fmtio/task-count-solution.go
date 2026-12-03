package main

import (
	"bufio"
	"fmt"
	"strings"
)

func main() {
	text := "go is fun\nand go is fast"
	sc := bufio.NewScanner(strings.NewReader(text))
	sc.Split(bufio.ScanWords)
	n := 0
	for sc.Scan() {
		n++
	}
	fmt.Println("words:", n)
}
