package main

import (
	"fmt"
	"strconv"
	"strings"
)

func main() {
	var b strings.Builder
	for i := 1; i <= 5; i++ {
		b.WriteString(strconv.Itoa(i * i))
		if i < 5 {
			b.WriteByte(',')
		}
	}
	fmt.Println(b.String())

	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("4x2")
	fmt.Println(err)

	f, _ := strconv.ParseFloat("3.75", 64)
	fmt.Println(f*2, strconv.FormatInt(255, 2), strconv.Quote("hi\n"))
}
