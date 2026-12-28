package main

import (
	"fmt"
	"strings"
)

func match(pattern, path string) (map[string]string, bool) {
	a := strings.Split(pattern, "/")
	b := strings.Split(path, "/")
	vals := map[string]string{}
	for i := range a {
		if i < len(b) && strings.HasPrefix(a[i], "{") {
			vals[strings.Trim(a[i], "{}")] = b[i]
		}
	}
	return vals, true
}

func main() {
	for _, path := range []string{"/accounts/7", "/accounts/7/notes", "/reports/7"} {
		vals, ok := match("/accounts/{id}", path)
		fmt.Println(ok, vals["id"])
	}
}
