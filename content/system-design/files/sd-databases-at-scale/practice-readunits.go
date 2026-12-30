// 3.7 Databases at scale
// Assignment: A table that charges for reading. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-readunits.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"fmt"
	"strings"
)

// Options of a query. What is left out has its zero value: no prefix, no limit, no condition.
type Options struct {
	Prefix string
	Newest bool
	Limit  int
	Strong bool
	Where  func(sk string) bool
}

type Table struct{}

func NewTable() *Table { return &Table{} }

func (t *Table) Put(pk, sk string, size int) {
	// your code here
}

func (t *Table) Query(pk string, o Options) ([]string, float64) {
	// your code here
	return nil, 0
}

func demo() *Table {
	t := NewTable()
	for n := 1; n < 10; n++ {
		t.Put("c1", fmt.Sprintf("ORDER#%d", n), 1000)
	}
	t.Put("c1", "PROFILE", 200)
	t.Put("c2", "ORDER#1", 9000)
	return t
}

// both puts the two results of Query into one list, so that the tests can print them.
func both(keys []string, units float64) []any { return []any{keys, units} }

func onlyUnits(_ []string, units float64) float64 { return units }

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
	bbCheck("both(demo().Query(\"c1\", Options{Prefix: \"PROFILE\", Strong: true}))", "[[\"PROFILE\"],1]", func() any {
		return both(demo().Query("c1", Options{Prefix: "PROFILE", Strong: true}))
	})
	bbCheck("both(demo().Query(\"c1\", Options{Prefix: \"ORDER#\", Newest: true, Limit: 3}))", "[[\"ORDER#9\",\"ORDER#8\",\"ORDER#7\"],0.5]", func() any {
		return both(demo().Query("c1", Options{Prefix: "ORDER#", Newest: true, Limit: 3}))
	})
	bbCheck("onlyUnits(demo().Query(\"c1\", Options{Prefix: \"ORDER#\", Strong: true}))", "3", func() any {
		return onlyUnits(demo().Query("c1", Options{Prefix: "ORDER#", Strong: true}))
	})
	bbCheck("both(demo().Query(\"c1\", Options{Prefix: \"ORDER#\", Strong: true, Where: func(sk string) bool { return strings.HasSuffix(sk, \"4\") }}))", "[[\"ORDER#4\"],3]", func() any {
		return both(demo().Query("c1", Options{Prefix: "ORDER#", Strong: true, Where: func(sk string) bool { return strings.HasSuffix(sk, "4") }}))
	})
	bbCheck("both(demo().Query(\"c2\", Options{Strong: false}))", "[[\"ORDER#1\"],1.5]", func() any {
		return both(demo().Query("c2", Options{Strong: false}))
	})
	bbCheck("both(demo().Query(\"nobody\", Options{Strong: true}))", "[[],1]", func() any {
		return both(demo().Query("nobody", Options{Strong: true}))
	})
}
