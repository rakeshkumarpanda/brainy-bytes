package main

import (
	_ "embed"
	"fmt"
	"strings"
)

//go:embed banner.txt
var banner string

func main() {
	fmt.Println(strings.TrimSpace(banner))
	fmt.Println("length:", len(banner))
}
