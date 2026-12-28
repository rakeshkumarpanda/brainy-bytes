// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "tuples" in Go, from the Brainy Bytes System Design subject.
// Run it with go run tuples.go.

// Relations as facts, in the style of Zanzibar. Who can see a document?
package main

import (
	"fmt"
	"slices"
	"strings"
)

type Fact struct{ thing, relation, who string }

func (f Fact) String() string { return f.thing + " " + f.relation + " " + f.who }

var facts = []Fact{
	{"doc:diary", "owner", "asha"},
	{"doc:plan", "owner", "ben"},
	{"doc:plan", "parent", "folder:tea"},
	{"folder:tea", "viewer", "group:team#member"},
	{"group:leads", "member", "carl"},
	{"group:team", "member", "asha"},
	{"group:team", "member", "group:leads#member"},
}

// rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
var stronger = map[string]string{"viewer": "editor", "editor": "owner"}

var asked int

// check returns the chain of facts that gives this person the relation, or nil.
func check(thing, relation, person string, path ...Fact) []Fact {
	asked++
	if len(path) > 8 { // groups may contain each other, so stop somewhere
		return nil
	}
	for _, f := range facts {
		if f.thing != thing || f.relation != relation {
			continue
		}
		step := append(slices.Clone(path), f)
		if f.who == person {
			return step
		}
		if group, role, whole := strings.Cut(f.who, "#"); whole { // a whole group: ask whether the person is in it
			if found := check(group, role, person, step...); found != nil {
				return found
			}
		}
	}
	if better := stronger[relation]; better != "" {
		if found := check(thing, better, person, path...); found != nil {
			return found
		}
	}
	if relation == "viewer" {
		for _, f := range facts {
			if f.thing == thing && f.relation == "parent" {
				return check(f.who, "viewer", person, append(slices.Clone(path), f)...)
			}
		}
	}
	return nil
}

func answer(chain []Fact) string {
	if chain == nil {
		return "no"
	}
	return "yes"
}

func main() {
	for _, q := range []Fact{{"doc:plan", "viewer", "carl"}, {"doc:plan", "viewer", "ben"}, {"doc:plan", "editor", "asha"}, {"doc:diary", "viewer", "carl"}} {
		asked = 0
		chain := check(q.thing, q.relation, q.who)
		fmt.Printf("%s %s of %s: %s (%d checks)\n", q.who, q.relation, q.thing, answer(chain), asked)
		for _, step := range chain {
			fmt.Println("     because", step)
		}
	}
	facts = slices.DeleteFunc(facts, func(f Fact) bool { return f == Fact{"group:leads", "member", "carl"} })
	fmt.Println("carl leaves the leads:", answer(check("doc:plan", "viewer", "carl")))
}
