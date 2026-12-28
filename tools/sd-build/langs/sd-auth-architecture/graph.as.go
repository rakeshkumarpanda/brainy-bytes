//== starter
type fact struct{ who, what string }

func may(facts []fact, person, thing string) []string {
	// your code here. Return nil if there is no chain
	return []string{}
}
//== solution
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
//== tests
may([]fact{{"carl", "leads"}, {"leads", "team"}, {"team", "tea"}, {"tea", "plan"}}, "carl", "plan")
may([]fact{{"carl", "leads"}, {"team", "tea"}, {"tea", "plan"}}, "carl", "plan")
may([]fact{{"a", "g"}, {"g", "h"}, {"h", "g"}, {"h", "d"}}, "a", "d")
may([]fact{{"a", "z"}, {"a", "b"}, {"z", "d"}, {"b", "d"}}, "a", "d")
may([]fact{{"a", "b"}, {"b", "c"}, {"c", "d"}, {"a", "z"}, {"z", "d"}}, "a", "d")
may([]fact{{"g", "h"}, {"h", "g"}}, "a", "g")
