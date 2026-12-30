// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: Is there a path?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-graph.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import (
	"slices"
	"strings"
)

type fact struct{ who, what string }

func may(facts []fact, person, thing string) []string {
	facts = slices.Clone(facts)
	slices.SortFunc(facts, func(a, b fact) int { return strings.Compare(a.what, b.what) })
	chains := [][]string{{person}} // in alphabetical order on every level
	seen := map[string]bool{person: true}
	for len(chains) > 0 {
		var longer [][]string
		for _, chain := range chains {
			for _, f := range facts {
				if f.who != chain[len(chain)-1] || seen[f.what] {
					continue
				}
				next := append(slices.Clone(chain), f.what)
				if f.what == thing {
					return next
				}
				seen[f.what] = true
				longer = append(longer, next)
			}
		}
		chains = longer
	}
	return nil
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
	bbCheck("may([]fact{{\"carl\", \"leads\"}, {\"leads\", \"team\"}, {\"team\", \"tea\"}, {\"tea\", \"plan\"}}, \"carl\", \"plan\")", "[\"carl\",\"leads\",\"team\",\"tea\",\"plan\"]", func() any {
		return may([]fact{{"carl", "leads"}, {"leads", "team"}, {"team", "tea"}, {"tea", "plan"}}, "carl", "plan")
	})
	bbCheck("may([]fact{{\"carl\", \"leads\"}, {\"team\", \"tea\"}, {\"tea\", \"plan\"}}, \"carl\", \"plan\")", "null", func() any {
		return may([]fact{{"carl", "leads"}, {"team", "tea"}, {"tea", "plan"}}, "carl", "plan")
	})
	bbCheck("may([]fact{{\"a\", \"g\"}, {\"g\", \"h\"}, {\"h\", \"g\"}, {\"h\", \"d\"}}, \"a\", \"d\")", "[\"a\",\"g\",\"h\",\"d\"]", func() any {
		return may([]fact{{"a", "g"}, {"g", "h"}, {"h", "g"}, {"h", "d"}}, "a", "d")
	})
	bbCheck("may([]fact{{\"a\", \"z\"}, {\"a\", \"b\"}, {\"z\", \"d\"}, {\"b\", \"d\"}}, \"a\", \"d\")", "[\"a\",\"b\",\"d\"]", func() any {
		return may([]fact{{"a", "z"}, {"a", "b"}, {"z", "d"}, {"b", "d"}}, "a", "d")
	})
	bbCheck("may([]fact{{\"a\", \"b\"}, {\"b\", \"c\"}, {\"c\", \"d\"}, {\"a\", \"z\"}, {\"z\", \"d\"}}, \"a\", \"d\")", "[\"a\",\"z\",\"d\"]", func() any {
		return may([]fact{{"a", "b"}, {"b", "c"}, {"c", "d"}, {"a", "z"}, {"z", "d"}}, "a", "d")
	})
	bbCheck("may([]fact{{\"g\", \"h\"}, {\"h\", \"g\"}}, \"a\", \"g\")", "null", func() any {
		return may([]fact{{"g", "h"}, {"h", "g"}}, "a", "g")
	})
}
