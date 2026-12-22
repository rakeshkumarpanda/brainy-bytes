package main

import (
	"fmt"
	"os"
	"text/template"
)

type User struct{ Name string }

func main() {
	_, err := template.New("bad").Parse("Hello {{.Name}")
	fmt.Println("parse error:", err)

	t := template.Must(template.New("t").Parse("Hi {{.Nmae}}\n"))
	err = t.Execute(os.Stdout, User{Name: "Asha"})
	fmt.Println("exec error:", err)

	m := template.Must(template.New("m").Parse("City: {{.city}}\n"))
	m.Execute(os.Stdout, map[string]string{})
	strict := template.Must(template.New("m").Option("missingkey=error").Parse("City: {{.city}}\n"))
	err = strict.Execute(os.Stdout, map[string]string{})
	fmt.Println("\nstrict error:", err)
}
