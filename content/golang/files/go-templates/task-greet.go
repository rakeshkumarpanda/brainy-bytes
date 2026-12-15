package main

import (
	"os"
	"text/template"
)

type Card struct {
	Festival string
	To       string
	From     []string
}

func main() {
	const card = `TODO`
	t := template.Must(template.New("card").Parse(card))
	t.Execute(os.Stdout, Card{"Diwali", "Meera", []string{"Ravi", "Asha"}})
}
