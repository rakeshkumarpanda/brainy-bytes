package main

import (
	"flag"
	"fmt"
	"time"
)

func main() {
	fs := flag.NewFlagSet("serve", flag.ContinueOnError)
	port := fs.Int("port", 8080, "port to listen on")
	verbose := fs.Bool("v", false, "print more details")
	name := fs.String("name", "site", "site name")
	wait := fs.Duration("timeout", 5*time.Second, "shutdown timeout")

	err := fs.Parse([]string{"-port", "9000", "-v", "--timeout=30s", "start", "./public"})
	fmt.Println("error:", err)
	fmt.Println(*port, *verbose, *name, *wait)
	fmt.Println("rest:", fs.Args(), fs.NArg())
}
