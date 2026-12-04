package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
	"strings"
)

func main() {
	src := strings.NewReader("Hello, Gopher!")
	buf := make([]byte, 5)
	for {
		n, err := src.Read(buf)
		fmt.Printf("read %d bytes: %q\n", n, buf[:n])
		if err == io.EOF {
			break
		}
	}

	var out bytes.Buffer
	n, _ := io.Copy(&out, strings.NewReader("copied text"))
	fmt.Println(n, out.String())

	fmt.Fprintf(os.Stdout, "Fprintf writes to any %s\n", "io.Writer")
	all, _ := io.ReadAll(io.LimitReader(strings.NewReader("abcdefgh"), 3))
	fmt.Println(string(all))
}
