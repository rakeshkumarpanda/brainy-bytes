// 7.4 Changing data while the system runs
// Program "phases" in Go, from the Brainy Bytes System Design subject.
// Run it with go run phases.go.

// Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
package main

import "fmt"

type version struct {
	name   string
	reads  string
	writes []string
}

func (v version) short() string { return v.name[:2] }

// missing asks for a row that is written by one version and read by another: is the value not there?
func missing(writer, reader version) bool {
	row := map[string]string{}
	for _, column := range writer.writes {
		row[column] = "Asha"
	}
	_, there := row[reader.reads]
	return !there
}

func main() {
	versions := []version{
		{"v1 knows only name     ", "name", []string{"name"}},
		{"v2 writes both         ", "name", []string{"name", "full"}},
		{"v3 reads the new one   ", "full", []string{"name", "full"}},
		{"v4 forgets the old one ", "full", []string{"full"}},
	}

	fmt.Println("may both run at the same time?")
	for _, pair := range [][2]int{{0, 1}, {1, 2}, {2, 3}, {0, 2}, {0, 3}, {1, 3}} {
		a, b := versions[pair[0]], versions[pair[1]]
		verdict := "yes"
		if missing(a, b) || missing(b, a) {
			verdict = "no, a value would be missing"
		}
		fmt.Printf("  %s with %s: %s\n", a.short(), b.short(), verdict)
	}

	fmt.Println("the version on the left has written rows. Who can still read them?")
	for _, w := range versions {
		fmt.Printf("  %s", w.name)
		for _, r := range versions {
			word := "yes"
			if missing(w, r) {
				word = "no "
			}
			fmt.Printf(" %s %s", r.short(), word)
		}
		fmt.Println()
	}
}
