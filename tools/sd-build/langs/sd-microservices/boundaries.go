//@note The checked files are the same small Python files, and a pattern finds the imports in them. In Go the compiler does a part of this work: nobody outside may import a package that lies in a folder called internal, and a circle of imports is an error.
// A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
package main

import (
	"fmt"
	"regexp"
	"slices"
	"strings"
)

type file struct{ path, source string }

var program = []file{
	{"orders/api.py", "from catalogue.api import price\nfrom orders.rules import check"},
	{"orders/rules.py", "import datetime"},
	{"catalogue/api.py", "from catalogue.tables import Book"},
	{"catalogue/tables.py", "import json"},
	{"payment/api.py", "from orders.api import total"},
	{"reports/monthly.py", "from payment.tables import Card\nfrom orders.api import total"},
}

var mayUse = map[string][]string{
	"orders": {"catalogue"}, "catalogue": {}, "payment": {"orders"}, "reports": {"orders"},
}

var pattern = regexp.MustCompile(`(?m)^(?:from|import) ([\w.]+)`)

func imports(source string) []string {
	var names []string
	for _, match := range pattern.FindAllStringSubmatch(source, -1) {
		names = append(names, match[1])
	}
	return names
}

func check(program []file) []string {
	var found []string
	for _, f := range program {
		me, _, _ := strings.Cut(f.path, "/")
		for _, target := range imports(f.source) {
			other, inside, _ := strings.Cut(target, ".")
			if _, known := mayUse[other]; other == me || !known {
				continue // own module, or a library
			}
			if inside != "api" {
				found = append(found, fmt.Sprintf("%s: %s is private, use %s.api", f.path, target, other))
			}
			if !slices.Contains(mayUse[me], other) {
				found = append(found, fmt.Sprintf("%s: %s may not use %s", f.path, me, other))
			}
		}
	}
	return found
}

func main() {
	for _, line := range check(program) {
		fmt.Println(line)
	}
	program[1].source = "from payment.api import paid" // somebody is in a hurry
	fmt.Println("--- after the next commit")
	for _, line := range check(program) {
		fmt.Println(line)
	}
}
