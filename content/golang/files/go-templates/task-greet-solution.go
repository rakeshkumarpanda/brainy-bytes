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
	const card = `Happy {{.Festival}}, {{.To}}!
From: {{range $i, $n := .From}}{{if $i}}, {{end}}{{$n}}{{end}}
`
	t := template.Must(template.New("card").Parse(card))
	t.Execute(os.Stdout, Card{"Diwali", "Meera", []string{"Ravi", "Asha"}})
}
