package main

import (
	"html/template"
	"os"
)

const layout = `{{define "page"}}<html><title>{{block "title" .}}Shop{{end}}</title>
<body>{{template "content" .}}</body></html>
{{end}}`

const product = `{{define "title"}}{{.Name}} | Shop{{end}}
{{define "content"}}<h1>{{.Name}}</h1>
<p>{{.Review}}</p>
<a href="/search?q={{.Name}}" title="{{.Review}}">More like this</a>
<script>var name = {{.Name}};</script>{{end}}`

func main() {
	t := template.Must(template.New("site").Parse(layout))
	template.Must(t.Parse(product))

	data := map[string]string{
		"Name":   `Tea & "Biscuits"`,
		"Review": `<script>steal(document.cookie)</script> tasty!`,
	}
	t.ExecuteTemplate(os.Stdout, "page", data)
}
