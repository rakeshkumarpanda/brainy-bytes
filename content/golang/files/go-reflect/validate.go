package main

import (
	"fmt"
	"reflect"
	"strconv"
	"strings"
)

type Signup struct {
	Name  string `validate:"required,min=3"`
	Email string `validate:"required"`
	Age   int    `validate:"min=18"`
	Ref   string
}

func validate(x any) []string {
	var problems []string
	v := reflect.ValueOf(x)
	for f, fv := range v.Fields() {
		tag := f.Tag.Get("validate")
		if tag == "" {
			continue
		}
		for rule := range strings.SplitSeq(tag, ",") {
			name, arg, _ := strings.Cut(rule, "=")
			n, _ := strconv.Atoi(arg)
			switch {
			case name == "required" && fv.IsZero():
				problems = append(problems, f.Name+" is required")
			case name == "min" && fv.Kind() == reflect.String && fv.Len() < n:
				problems = append(problems, fmt.Sprintf("%s needs at least %d letters", f.Name, n))
			case name == "min" && fv.Kind() == reflect.Int && fv.Int() < int64(n):
				problems = append(problems, fmt.Sprintf("%s must be at least %d", f.Name, n))
			}
		}
	}
	return problems
}

func main() {
	fmt.Println(validate(Signup{Name: "Asha", Email: "asha@example.com", Age: 21}))
	for _, p := range validate(Signup{Name: "Al", Age: 15}) {
		fmt.Println("-", p)
	}

	t := reflect.TypeFor[Signup]()
	for f := range t.Fields() {
		fmt.Printf("%-5s %-6v tag=%q\n", f.Name, f.Type, f.Tag)
	}
}
