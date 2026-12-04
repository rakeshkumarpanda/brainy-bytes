package main

import (
	"flag"
	"fmt"
	"strings"
)

func main() {
	fs := flag.NewFlagSet("greet", flag.ContinueOnError)
	fs.Parse([]string{"-name", "Asha", "-shout"})
	msg := "hello, world!"
	_ = strings.ToUpper
	fmt.Println(msg)
}
