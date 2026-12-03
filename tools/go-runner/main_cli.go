//go:build !js

package main

import (
	"flag"
	"fmt"
	"io"
	"os"
	"time"
)

func main() {
	tr := flag.Bool("trace", false, "record steps")
	in := flag.String("stdin", "", "stdin text")
	flag.Parse()
	b, _ := io.ReadAll(os.Stdin)
	fmt.Print(toJSON(runGo(string(b), *in, *tr, 3000, 10*time.Second)))
}
