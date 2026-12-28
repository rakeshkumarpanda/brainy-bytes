// 3.1 Database basics for design
// Assignment: A left join with a lookup table. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-leftjoin.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type customer struct {
	id   int
	name string
}

type order struct{ id, customerID int }

// The result has one []any per line: the name and the number of the order. The number is nil for a customer without orders.
func leftJoin(customers []customer, orders []order) [][]any {
	byCustomer := map[int][]int{}
	for _, o := range orders {
		byCustomer[o.customerID] = append(byCustomer[o.customerID], o.id)
	}
	result := [][]any{}
	for _, c := range customers {
		if len(byCustomer[c.id]) == 0 {
			result = append(result, []any{c.name, nil})
		}
		for _, orderID := range byCustomer[c.id] {
			result = append(result, []any{c.name, orderID})
		}
	}
	return result
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("leftJoin([]customer{{1, \"Asha\"}, {2, \"Bilal\"}, {3, \"Chen\"}}, []order{{100, 1}, {101, 1}, {102, 2}})", "[[\"Asha\",100],[\"Asha\",101],[\"Bilal\",102],[\"Chen\",null]]", func() any {
		return leftJoin([]customer{{1, "Asha"}, {2, "Bilal"}, {3, "Chen"}}, []order{{100, 1}, {101, 1}, {102, 2}})
	})
	bbCheck("leftJoin([]customer{{5, \"Dina\"}}, nil)", "[[\"Dina\",null]]", func() any {
		return leftJoin([]customer{{5, "Dina"}}, nil)
	})
	bbCheck("leftJoin([]customer{{1, \"A\"}, {2, \"B\"}}, []order{{9, 2}, {8, 7}, {7, 2}})", "[[\"A\",null],[\"B\",9],[\"B\",7]]", func() any {
		return leftJoin([]customer{{1, "A"}, {2, "B"}}, []order{{9, 2}, {8, 7}, {7, 2}})
	})
	bbCheck("leftJoin(nil, []order{{1, 1}})", "[]", func() any {
		return leftJoin(nil, []order{{1, 1}})
	})
}
