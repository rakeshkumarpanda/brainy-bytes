package main

import (
	"bufio"
	"fmt"
	"os"
	"strconv"
	"strings"
)

func main() {
	in := bufio.NewScanner(os.Stdin)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()

	total := 0
	for in.Scan() {
		for _, word := range strings.Fields(in.Text()) {
			n, err := strconv.Atoi(word)
			if err != nil {
				fmt.Fprintf(out, "skip %q\n", word)
				continue
			}
			total += n
		}
	}
	fmt.Fprintln(out, "total:", total)
}
