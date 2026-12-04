package main

import (
	"bytes"
	"fmt"
	"sync"
)

var bufPool = sync.Pool{
	New: func() any {
		fmt.Println("  new buffer made")
		return new(bytes.Buffer)
	},
}

func render(name string) string {
	buf := bufPool.Get().(*bytes.Buffer)
	buf.Reset()
	defer bufPool.Put(buf)
	buf.WriteString("Hello, ")
	buf.WriteString(name)
	return buf.String()
}

func main() {
	for _, n := range []string{"Asha", "Ravi", "Meena"} {
		fmt.Println(render(n))
	}
}
