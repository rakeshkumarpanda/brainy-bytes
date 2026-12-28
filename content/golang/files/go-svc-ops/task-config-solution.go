package main

import (
	"fmt"
	"strconv"
	"strings"
)

func check(env map[string]string) []string {
	var bad []string
	if _, err := strconv.Atoi(env["PORT"]); err != nil {
		bad = append(bad, "PORT is not a number")
	}
	if env["DB"] == "" {
		bad = append(bad, "DB is required")
	}
	return bad
}

func main() {
	for _, env := range []map[string]string{{"PORT": "80a"}, {"PORT": "80", "DB": "bank"}} {
		bad := check(env)
		fmt.Printf("%d problems: %s\n", len(bad), strings.Join(bad, ", "))
	}
}
