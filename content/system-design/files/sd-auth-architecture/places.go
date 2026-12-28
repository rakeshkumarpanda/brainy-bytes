// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "places" in Go, from the Brainy Bytes System Design subject.
// Run it with go run places.go.

// One request passes a gateway and a service. Which check catches which mistake?
package main

import "fmt"

type Order struct {
	owner string
	sum   int
}

var (
	orders   = map[int]Order{1: {"asha", 40}, 2: {"ben", 900}}
	sessions = map[string]string{"s-asha": "asha", "s-ben": "ben"}
)

func service(user, method string, number int, checksOwner bool) string {
	order, found := orders[number]
	if !found || checksOwner && order.owner != user {
		return "404" // the same answer for foreign and for missing orders
	}
	return fmt.Sprintf("200 sum %d", order.sum)
}

func gateway(session, method string, number int, checksOwner bool) string {
	user, known := sessions[session]
	if !known {
		return "401" // we do not know you
	}
	if method == "DELETE" {
		return "403" // we know you, and customers may not do this
	}
	return service(user, method, number, checksOwner)
}

func main() {
	for _, r := range []struct {
		text, session, method string
		number                int
	}{
		{"no login", "", "GET", 1},
		{"asha deletes", "s-asha", "DELETE", 1},
		{"asha, her own", "s-asha", "GET", 1},
		{"asha, the order of ben", "s-asha", "GET", 2},
		{"asha, no such order", "s-asha", "GET", 9},
	} {
		careless := gateway(r.session, r.method, r.number, false)
		careful := gateway(r.session, r.method, r.number, true)
		fmt.Printf("%-23s gateway only: %-12s with the owner check: %s\n", r.text, careless, careful)
	}
	fmt.Println("somebody inside calls the service directly:", service("nobody", "GET", 2, false), "|", service("nobody", "GET", 2, true))
}
