// @note A value is a struct with the field gone, which marks the tombstone. The zero value of a text could not do this job, because an empty text is a normal value. The function slices.BinarySearchFunc looks for a key by halving.
// A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strings"
)

const limit = 4 // entries in the memtable

type entry struct {
	key   int
	value string
	gone  bool // the tombstone
}

type Tree struct {
	memtable map[int]entry
	files    [][]entry // newest first, each sorted by the key
	written  int       // entries written to disk, for the write amplification
}

func text(e entry) string {
	if e.gone {
		return "nil"
	}
	return e.value
}

func show(file []entry) string {
	var parts []string
	for _, e := range file {
		parts = append(parts, fmt.Sprintf("(%d, %s)", e.key, text(e)))
	}
	return "[" + strings.Join(parts, ", ") + "]"
}

func sortedFile(table map[int]entry) []entry {
	var file []entry
	for _, e := range table {
		file = append(file, e)
	}
	slices.SortFunc(file, func(a, b entry) int { return cmp.Compare(a.key, b.key) })
	return file
}

func (t *Tree) put(e entry) {
	t.memtable[e.key] = e
	if len(t.memtable) == limit {
		t.files = slices.Insert(t.files, 0, sortedFile(t.memtable))
		t.written += limit
		t.memtable = map[int]entry{}
	}
}

// get returns the value as text and the number of files that were opened.
func (t *Tree) get(key int) (string, int) {
	if e, ok := t.memtable[key]; ok {
		return text(e), 0
	}
	for i, file := range t.files {
		// halving, because the file is sorted
		at, ok := slices.BinarySearchFunc(file, key, func(e entry, key int) int { return cmp.Compare(e.key, key) })
		if ok {
			return text(file[at]), i + 1
		}
	}
	return "nil", len(t.files)
}

func (t *Tree) compact() {
	newest := map[int]entry{}
	for i := len(t.files) - 1; i >= 0; i-- { // oldest first, so newer values overwrite
		for _, e := range t.files[i] {
			newest[e.key] = e
		}
	}
	for key, e := range newest {
		if e.gone {
			delete(newest, key)
		}
	}
	t.files = [][]entry{sortedFile(newest)}
	t.written += len(newest)
}

func main() {
	t := &Tree{memtable: map[int]entry{}}
	for i, key := range []int{5, 9, 2, 7, 5, 1, 8, 2, 9, 3, 5, 6} {
		t.put(entry{key: key, value: fmt.Sprintf("v%d", i+1)})
	}
	t.put(entry{key: 7, gone: true})
	t.put(entry{key: 4, value: "v13"})
	t.put(entry{key: 6, gone: true})
	t.put(entry{key: 8, value: "v14"})

	for _, file := range t.files {
		fmt.Println(show(file))
	}
	for _, key := range []int{8, 1, 7, 100} {
		value, looked := t.get(key)
		fmt.Printf("get %d: %s, %d files opened\n", key, value, looked)
	}
	t.compact()
	fmt.Println("after compaction:", show(t.files[0]))
	value, looked := t.get(1)
	fmt.Printf("get 1: (%s, %d)  entries written for 16 puts: %d\n", value, looked, t.written)
}
