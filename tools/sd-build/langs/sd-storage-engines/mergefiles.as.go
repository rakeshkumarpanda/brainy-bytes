//== starter
type entry struct {
	key   int
	value string
	gone  bool // true for a tombstone, then value is empty
}

// show turns the entries into lists that the tests can print. A tombstone has nil as its value.
func show(entries []entry) [][]any {
	result := [][]any{}
	for _, e := range entries {
		if e.gone {
			result = append(result, []any{e.key, nil})
		} else {
			result = append(result, []any{e.key, e.value})
		}
	}
	return result
}

func mergeFiles(files [][]entry, last bool) []entry {
	// your code here
	return []entry{{0, "?", false}}
}
//== solution
import "sort"

type entry struct {
	key   int
	value string
	gone  bool // true for a tombstone, then value is empty
}

// show turns the entries into lists that the tests can print. A tombstone has nil as its value.
func show(entries []entry) [][]any {
	result := [][]any{}
	for _, e := range entries {
		if e.gone {
			result = append(result, []any{e.key, nil})
		} else {
			result = append(result, []any{e.key, e.value})
		}
	}
	return result
}

func mergeFiles(files [][]entry, last bool) []entry {
	newest := map[int]entry{}
	for i := len(files) - 1; i >= 0; i-- {
		for _, e := range files[i] {
			newest[e.key] = e
		}
	}
	var result []entry
	for _, e := range newest {
		if !last || !e.gone {
			result = append(result, e)
		}
	}
	sort.Slice(result, func(i, j int) bool { return result[i].key < result[j].key })
	return result
}
//== tests
show(mergeFiles([][]entry{{{1, "new", false}, {3, "c", false}}, {{1, "old", false}, {2, "b", false}}}, true))
show(mergeFiles([][]entry{{{2, "", true}}, {{1, "a", false}, {2, "b", false}}}, true))
show(mergeFiles([][]entry{{{2, "", true}}, {{1, "a", false}, {2, "b", false}}}, false))
show(mergeFiles([][]entry{{{5, "z", false}}, {{5, "", true}}, {{5, "y", false}}}, true))
show(mergeFiles(nil, true))
