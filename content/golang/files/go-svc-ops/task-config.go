package main

import (
	"fmt"
	"strconv"
	"strings"
)

func check(env map[string]string) []string {
	var bad []string
	if _, err := strconv.Atoi(env["PORT"]); err != nil {
		return append(bad, "PORT is not a number")
	}
	return bad
}

func main() {
	for _, env := range []map[string]string{{"PORT": "80a"}, {"PORT": "80", "DB": "bank"}} {
		bad := check(env)
		fmt.Printf("%d problems: %s\n", len(bad), strings.Join(bad, ", "))
	}
}
