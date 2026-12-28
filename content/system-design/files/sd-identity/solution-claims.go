// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Ask the questions in the right order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-claims.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

import "slices"

type token struct {
	alg    string
	sealOK bool
	iss    string
	aud    any // a string or a []string
	exp    int // 0 means that the claim is missing
	sub    string
}

func decide(t token, rules map[string]string, now int) string {
	method, known := rules[t.iss]
	if !known || t.iss == "me" {
		return "issuer"
	}
	if t.alg != method {
		return "method"
	}
	if !t.sealOK {
		return "seal"
	}
	audience, isList := t.aud.([]string)
	if text, isText := t.aud.(string); isText && !isList {
		audience = []string{text} // one text becomes a list
	}
	if !slices.Contains(audience, rules["me"]) {
		return "audience"
	}
	if t.exp == 0 || now >= t.exp+30 {
		return "expired"
	}
	return "ok " + t.sub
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
	bbCheck("decide(token{\"RS256\", true, \"L\", \"orders\", 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 50)", "\"ok asha\"", func() any {
		return decide(token{"RS256", true, "L", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
	})
	bbCheck("decide(token{\"none\", false, \"L\", \"orders\", 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 50)", "\"method\"", func() any {
		return decide(token{"none", false, "L", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
	})
	bbCheck("decide(token{\"RS256\", true, \"L\", []string{\"photos\", \"mail\"}, 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 50)", "\"audience\"", func() any {
		return decide(token{"RS256", true, "L", []string{"photos", "mail"}, 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
	})
	bbCheck("decide(token{\"RS256\", true, \"L\", \"my-orders\", 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 50)", "\"audience\"", func() any {
		return decide(token{"RS256", true, "L", "my-orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
	})
	bbCheck("decide(token{\"RS256\", true, \"L\", []string{\"orders\"}, 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 129)", "\"ok asha\"", func() any {
		return decide(token{"RS256", true, "L", []string{"orders"}, 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 129)
	})
	bbCheck("decide(token{\"RS256\", true, \"L\", []string{\"orders\"}, 0, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 5)", "\"expired\"", func() any {
		return decide(token{"RS256", true, "L", []string{"orders"}, 0, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 5)
	})
	bbCheck("decide(token{\"orders\", true, \"me\", \"orders\", 100, \"asha\"}, map[string]string{\"L\": \"RS256\", \"me\": \"orders\"}, 50)", "\"issuer\"", func() any {
		return decide(token{"orders", true, "me", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
	})
}
