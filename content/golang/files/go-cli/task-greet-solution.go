package main

import (
	"flag"
	"fmt"
	"strings"
)

func main() {
	fs := flag.NewFlagSet("greet", flag.ContinueOnError)
	name := fs.String("name", "world", "who to greet")
	shout := fs.Bool("shout", false, "use capitals")
	fs.Parse([]string{"-name", "Asha", "-shout"})
	msg := "hello, " + *name + "!"
	if *shout {
		msg = strings.ToUpper(msg)
	}
	fmt.Println(msg)
}
