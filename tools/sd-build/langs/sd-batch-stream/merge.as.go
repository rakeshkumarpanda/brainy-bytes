//== starter
type row struct {
	key   int
	value string
}

// A match holds the key, the left value and the right value: match{1, "a", "x"}
type match []any

func mergeJoin(left, right []row) []match {
	result := []match{}
	// your code here
	return result
}
//== solution
type row struct {
	key   int
	value string
}

// A match holds the key, the left value and the right value: match{1, "a", "x"}
type match []any

func mergeJoin(left, right []row) []match {
	result := []match{}
	i, j := 0, 0
	for i < len(left) && j < len(right) {
		key := left[i].key
		if key < right[j].key {
			i++
			continue
		}
		if key > right[j].key {
			j++
			continue
		}
		first := j // the group of the right side goes from first to j
		for j < len(right) && right[j].key == key {
			j++
		}
		for ; i < len(left) && left[i].key == key; i++ {
			for _, r := range right[first:j] {
				result = append(result, match{key, left[i].value, r.value})
			}
		}
	}
	return result
}
//== tests
mergeJoin([]row{{1, "a"}, {2, "b"}}, []row{{1, "x"}, {3, "z"}})
mergeJoin([]row{{1, "a"}, {1, "b"}}, []row{{1, "x"}, {1, "y"}})
mergeJoin([]row{{2, "a"}}, []row{{1, "x"}, {2, "y"}, {2, "z"}, {5, "q"}})
mergeJoin(nil, []row{{1, "x"}})
mergeJoin([]row{{1, "a"}, {3, "c"}, {3, "d"}}, []row{{2, "x"}, {3, "y"}})
