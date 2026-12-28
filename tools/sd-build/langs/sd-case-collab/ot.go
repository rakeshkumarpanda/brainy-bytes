//@note A change is a small struct. It is copied when it is handed to a function, so rewrite may change its own copy. Go stops the program at a place behind the end of a text, so the function use looks first.
// Rewriting changes, and a test of every possible pair on a small text.
package main

import "fmt"

type change struct {
	kind string // "ins", "del" or "none"
	p    int
	ch   string
}

func use(text string, c change) string {
	p := min(c.p, len(text)) // a place behind the end means the end
	switch c.kind {
	case "ins":
		return text[:p] + c.ch + text[p:]
	case "del":
		return text[:p] + text[min(p+1, len(text)):]
	}
	return text
}

// rewrite gets a change that was counted before other happened. It returns a change that does the same afterwards.
func rewrite(mine, other change, otherFirst bool) change {
	p, q := mine.p, other.p
	switch {
	case mine.kind == "none" || other.kind == "none":
		return mine
	case other.kind == "ins":
		if q < p || (q == p && (mine.kind == "del" || otherFirst)) {
			mine.p++
		}
	case q < p:
		mine.p--
	case mine.kind == "del" && q == p:
		return change{kind: "none"} // it is gone already
	}
	return mine
}

func main() {
	text := "abc"
	var changes []change
	for p := range 4 {
		changes = append(changes, change{"ins", p, "X"}, change{"ins", p, "Y"})
	}
	for p := range 3 {
		changes = append(changes, change{kind: "del", p: p})
	}

	plain, clever := 0, 0
	for _, a := range changes { // Asha
		for _, b := range changes { // Ben, at the same moment
			if use(use(text, a), b) != use(use(text, b), a) {
				plain++
			}
			atAsha := use(use(text, a), rewrite(b, a, true))
			atBen := use(use(text, b), rewrite(a, b, false))
			if atAsha != atBen {
				clever++
			}
		}
	}
	fmt.Println(len(changes)*len(changes), "pairs of changes")
	fmt.Println("screens differ without rewriting:", plain)
	fmt.Println("screens differ with rewriting:   ", clever)
}
