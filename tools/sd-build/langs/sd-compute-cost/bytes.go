//@varies The package encoding/json writes no spaces after commas and colons. The plain answer is therefore about a tenth smaller than the one in the text, and the two sums for it are 20 and 34 dollars in place of 22 and 38.
// What one answer costs on its way, before and after packing it.
package main

import (
	"bytes"
	"compress/gzip"
	"encoding/json"
	"fmt"
	"log"
)

type order struct {
	OrderID    int    `json:"order_id"`
	Status     string `json:"status"`
	City       string `json:"city"`
	TotalCents int    `json:"total_cents"`
}

// row is what the list on the phone really shows.
type row struct {
	OrderID int    `json:"order_id"`
	Status  string `json:"status"`
}

const (
	perMonth        = 50_000_000        // answers per month
	out, nat, zones = 0.09, 0.045, 0.02 // dollars per GB, AWS N. Virginia, 25 December 2026
)

func encode(value any) []byte {
	text, err := json.Marshal(value)
	if err != nil {
		log.Fatal(err)
	}
	return text
}

func packed(text []byte) []byte {
	var result bytes.Buffer
	w := gzip.NewWriter(&result)
	if _, err := w.Write(text); err != nil {
		log.Fatal(err)
	}
	if err := w.Close(); err != nil {
		log.Fatal(err)
	}
	return result.Bytes()
}

func main() {
	var orders []order
	var small []row
	for i := range 60 {
		o := order{100000 + i, "delivered", "Pune", 1999 + i*7}
		orders = append(orders, o)
		small = append(small, row{o.OrderID, o.Status})
	}
	plain := encode(orders)
	answers := []struct {
		name string
		text []byte
	}{
		{"everything, plain", plain},
		{"everything, gzip", packed(plain)},
		{"two fields, gzip", packed(encode(small))},
	}
	for _, a := range answers {
		size := float64(len(a.text))
		gb := size * perMonth / 1e9
		fmt.Printf("%s: about %.1f KB, %.0f GB per month, to the internet %.0f dollars\n", a.name, size/1000, gb, gb*out)
	}
	gb := float64(len(plain)) * perMonth / 1e9
	fmt.Printf("the plain one through a NAT gateway and between two zones as well: %.0f dollars\n", gb*(out+nat+zones))
}
