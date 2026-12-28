// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: Is there a path?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-graph.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type fact struct{ who, what string }

func may(facts []fact, person, thing string) []string {
	// your code here. Return nil if there is no chain
	return []string{}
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
