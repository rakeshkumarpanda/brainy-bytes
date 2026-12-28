//@note The header names and values go into a map, which does the work of the dictionary in the Python version. The function strings.Cut splits a text at the first place where a mark appears, as partition does.
// What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
package main

import (
	"fmt"
	"strings"
)

func main() {
	raw := "GET /menu?table=7 HTTP/1.1\r\n" +
		"Host: shop.example\r\n" +
		"Accept: text/html\r\n" +
		"Cookie: session=ab12\r\n" +
		"\r\n"

	head, body, _ := strings.Cut(raw, "\r\n\r\n")
	lines := strings.Split(head, "\r\n")
	first := strings.Split(lines[0], " ")
	method, target, version := first[0], first[1], first[2]
	path, query, _ := strings.Cut(target, "?")
	headers := map[string]string{}
	for _, line := range lines[1:] {
		name, value, _ := strings.Cut(line, ":")
		headers[strings.ToLower(strings.TrimSpace(name))] = strings.TrimSpace(value)
	}

	fmt.Println("method :", method)
	fmt.Println("path   :", path)
	fmt.Println("query  :", query)
	fmt.Println("version:", version)
	fmt.Println("host   :", headers["host"])
	fmt.Println("cookie :", headers["cookie"])
	fmt.Printf("body   : %q\n", body)
}
