package main

import (
	"os"
	"strings"
	"text/template"
)

type Item struct {
	Name  string
	Qty   int
	Price float64
}

type Bill struct {
	Shop  string
	Items []Item
	Paid  bool
}

const bill = `{{.Shop | upper}}
{{range $i, $it := .Items}}{{add $i 1}}. {{printf "%-8s" $it.Name}} x{{$it.Qty}}  ₹{{printf "%.2f" (total $it)}}
{{else}}No items.
{{end}}{{if .Paid}}Paid, thank you!{{else}}Please pay at the counter.{{end}}
{{range 3}}*{{end}}
`

func main() {
	funcs := template.FuncMap{
		"upper": strings.ToUpper,
		"add":   func(a, b int) int { return a + b },
		"total": func(it Item) float64 { return float64(it.Qty) * it.Price },
	}
	t := template.Must(template.New("bill").Funcs(funcs).Parse(bill))

	t.Execute(os.Stdout, Bill{Shop: "Sharma Sweets", Items: []Item{{"Ladoo", 4, 15}, {"Samosa", 2, 12.5}}, Paid: true})
	t.Execute(os.Stdout, Bill{Shop: "Empty Cart"})
}
