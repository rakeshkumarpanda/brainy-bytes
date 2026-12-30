//== starter
type row struct {
	id   int
	name string
	full string // empty if nothing is there yet
}

// both puts the two results of portion into one list, so that the tests can print them.
// The last bookmark is 0 if there are no more rows, and the tests print it as null.
func both(filled, last int) []any {
	if last == 0 {
		return []any{filled, nil}
	}
	return []any{filled, last}
}

func portion(rows []row, last, size int) (filled, newLast int) {
	// your code here. rows shares its memory with the caller, so rows[i].full = ... changes the table
	return -1, 0
}
//== solution
type row struct {
	id   int
	name string
	full string // empty if nothing is there yet
}

// both puts the two results of portion into one list, so that the tests can print them.
// The last bookmark is 0 if there are no more rows, and the tests print it as null.
func both(filled, last int) []any {
	if last == 0 {
		return []any{filled, nil}
	}
	return []any{filled, last}
}

func portion(rows []row, last, size int) (filled, newLast int) {
	for i := range rows {
		if rows[i].id <= last || size == 0 {
			continue
		}
		if rows[i].full == "" {
			rows[i].full = rows[i].name
			filled++
		}
		newLast = rows[i].id
		size--
	}
	return filled, newLast
}
//== tests
both(portion([]row{{1, "a", ""}, {4, "b", ""}, {9, "c", ""}}, 0, 2))
both(portion([]row{{1, "a", "A new"}, {4, "b", ""}}, 0, 2))
both(portion([]row{{1, "a", "x"}, {4, "b", "y"}, {9, "c", ""}}, 0, 2))
both(portion([]row{{1, "a", ""}}, 1, 2))
func(t []row) []any { return []any{both(portion(t, 0, 5)), t[0].full} }([]row{{3, "old", "Asha"}})
