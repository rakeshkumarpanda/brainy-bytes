package main

import (
	"fmt"
	"strings"
)

func match(pattern, path string) (map[string]string, bool) {
	a := strings.Split(pattern, "/")
	b := strings.Split(path, "/")
	if len(a) != len(b) {
		return nil, false
	}
	vals := map[string]string{}
	for i := range a {
		if strings.HasPrefix(a[i], "{") {
			vals[strings.Trim(a[i], "{}")] = b[i]
		} else if a[i] != b[i] {
			return nil, false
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
