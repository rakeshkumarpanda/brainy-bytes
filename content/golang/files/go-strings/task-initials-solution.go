package main

import (
	"fmt"
	"strings"
)

func main() {
	name := "asha meera rao"
	var b strings.Builder
	for _, w := range strings.Fields(name) {
		b.WriteString(strings.ToUpper(w[:1]))
	}
	fmt.Println(b.String())
}
