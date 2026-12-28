//@note The function os.Link gives a second name to a file and returns an error that is fs.ErrExist if the name is taken. The two writers are goroutines, and a WaitGroup lets both of them look before anybody commits.
// A table made of files. A commit swaps one small pointer, and readers never see half of a change.
package main

import (
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"log"
	"os"
	"path/filepath"
	"slices"
	"sync"
)

type dataFile struct {
	File           string
	Rows, Min, Max int
}

// lake is a table in one folder.
type lake struct{ home string }

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (l lake) path(name string) string { return filepath.Join(l.home, name) }

func (l lake) version(n int) string { return l.path(fmt.Sprintf("v%d.json", n)) }

func write(path string, data any) {
	text, err := json.Marshal(data)
	must(err)
	must(os.WriteFile(path, text, 0o600))
}

func load[T any](path string) (data []T) {
	text, err := os.ReadFile(path)
	must(err)
	must(json.Unmarshal(text, &data))
	return data
}

// newest is the highest version that exists. Real tables ask a catalog for this.
func (l lake) newest() (n int) {
	for {
		if _, err := os.Stat(l.version(n + 1)); err != nil {
			return n
		}
		n++
	}
}

func (l lake) files(version int) []dataFile {
	if version == 0 {
		return nil
	}
	return load[dataFile](l.version(version))
}

// commit makes version basedOn + 1. It returns false if somebody else has made it.
func (l lake) commit(basedOn int, files []dataFile) bool {
	draft := l.path("draft-" + rand.Text())
	write(draft, files)
	//@ One step that either works or fails. Two writers cannot both make version 4.
	err := os.Link(draft, l.version(basedOn+1)) // fails if the name is taken
	if errors.Is(err, fs.ErrExist) {
		//@ Somebody else was quicker.
		return false
	}
	must(err)
	return true
}

// add adds rows. Another writer may be quicker, then it looks again and tries again.
func (l lake) add(name string, looking *sync.WaitGroup, rows ...int) (tries int) {
	write(l.path(name), rows)
	//@ For each data file the list keeps the smallest and the largest value.
	data := dataFile{name, len(rows), slices.Min(rows), slices.Max(rows)}
	for {
		tries++
		version := l.newest()
		files := l.files(version)
		if looking != nil && tries == 1 {
			looking.Done()
			looking.Wait() // both have seen the same version
		}
		//@ After a conflict only the small list must be written again, not the data.
		if l.commit(version, append(files, data)) {
			return tries
		}
	}
}

func (l lake) read(version, atLeast int) (rows []int, said string) {
	files, opened := l.files(version), 0
	for _, f := range files {
		//@ Files that cannot contain a match are not even opened.
		if f.Max < atLeast {
			continue
		}
		opened++
		for _, row := range load[int](l.path(f.File)) {
			if row >= atLeast {
				rows = append(rows, row)
			}
		}
	}
	slices.Sort(rows)
	return rows, fmt.Sprintf("%d of %d files opened", opened, len(files))
}

func (l lake) describe(version, atLeast int) string {
	rows, said := l.read(version, atLeast)
	return fmt.Sprint(rows, " ", said)
}

func main() {
	home, err := os.MkdirTemp("", "lake-")
	must(err)
	defer os.RemoveAll(home)
	l := lake{home}
	l.add("a.data", nil, 3, 8, 12)
	l.add("b.data", nil, 20, 25, 31)
	//@ The file is there, and no list names it.
	write(l.path("c.data"), []int{99, 98}) // a writer that died before its commit
	fmt.Println("version", l.newest(), l.describe(l.newest(), 0))

	//@ Both writers read version 2 before either commits.
	var looking, writing sync.WaitGroup
	looking.Add(2)
	tries := make([]int, 2)
	for i, n := range []int{40, 50} {
		writing.Go(func() { tries[i] = l.add(fmt.Sprintf("%d.data", n), &looking, n) })
	}
	writing.Wait()
	slices.Sort(tries)
	fmt.Println("two writers at once, tries:", tries, " version", l.newest())
	fmt.Println("now:       ", l.describe(l.newest(), 0))
	//@ Old lists still exist, so the past can be read.
	fmt.Println("version 2: ", l.describe(2, 0))
	fmt.Println("above 30:  ", l.describe(l.newest(), 30))
	version := l.newest()
	rows, _ := l.read(version, 0)
	write(l.path("big.data"), rows)
	//@ Compaction is only another commit.
	l.commit(version, []dataFile{{"big.data", 8, 3, 50}}) // many small files become one
	fmt.Println("compacted: ", l.describe(l.newest(), 0), " version", l.newest())
}
