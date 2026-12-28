//== starter
type customer struct {
	id   int
	name string
}

type order struct{ id, customerID int }

// The result has one []any per line: the name and the number of the order. The number is nil for a customer without orders.
func leftJoin(customers []customer, orders []order) [][]any {
	// your code here
	return nil
}
//== solution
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
//== tests
leftJoin([]customer{{1, "Asha"}, {2, "Bilal"}, {3, "Chen"}}, []order{{100, 1}, {101, 1}, {102, 2}})
leftJoin([]customer{{5, "Dina"}}, nil)
leftJoin([]customer{{1, "A"}, {2, "B"}}, []order{{9, 2}, {8, 7}, {7, 2}})
leftJoin(nil, []order{{1, 1}})
