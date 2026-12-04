package main

import (
	"html/template"
	"os"
	tt "text/template"
)

func main() {
	comment := `<script>alert("hacked")</script>`
	page := `<p>{{.}}</p>` + "\n"

	unsafe := tt.Must(tt.New("t").Parse(page))
	unsafe.Execute(os.Stdout, comment)

	safe := template.Must(template.New("h").Parse(page))
	safe.Execute(os.Stdout, comment)
}
