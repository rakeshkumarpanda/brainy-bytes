// 6.8 Monolith to microservices and back
// Program "translate" in Go, from the Brainy Bytes System Design subject.
// Run it with go run translate.go.

// Two contexts use the same word, and an old system has words of its own. One place translates.
package main

import (
	"fmt"
	"strings"
)

type Recipient struct { // what the shipping context calls a customer
	Name      string
	Street    string
	NeedsRamp bool
}

type Payer struct { // what the payment context calls a customer
	Account string
	Trusted bool
}

type oldRow struct { // one row of the old system, exactly as it arrives
	NM1, NM2, STR, FLG, KTO string
	MAHN                    int
}

var old = map[string]oldRow{
	"K1": {NM1: "RAO", NM2: "Priya", STR: "Hill Road 4", FLG: "RX", KTO: "77-1", MAHN: 0},
	"K2": {NM1: "LEE", NM2: "Min", STR: "Lake View 9", FLG: "", KTO: "77-2", MAHN: 3},
}

// OldCustomers is the only place that knows the words of the old system.
type OldCustomers struct{}

func (OldCustomers) Recipient(key string) Recipient {
	r := old[key]
	name := r.NM2 + " " + r.NM1[:1] + strings.ToLower(r.NM1[1:])
	return Recipient{Name: name, Street: r.STR, NeedsRamp: strings.Contains(r.FLG, "R")}
}

func (OldCustomers) Payer(key string) Payer {
	r := old[key]
	return Payer{Account: r.KTO, Trusted: r.MAHN < 2}
}

func main() {
	door := OldCustomers{}
	for _, key := range []string{"K1", "K2"} {
		fmt.Printf("%+v\n", door.Recipient(key))
		fmt.Printf("   %+v\n", door.Payer(key))
	}
}
