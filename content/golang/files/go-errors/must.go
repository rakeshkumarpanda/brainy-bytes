package main

import (
	"fmt"
	"regexp"
)

var pinRe = regexp.MustCompile(`^[0-9]{6}$`)

func main() {
	fmt.Println(pinRe.MatchString("411001"), pinRe.MatchString("41100A"))

	_, err := regexp.Compile(`[a-`)
	fmt.Println(err != nil)
}
