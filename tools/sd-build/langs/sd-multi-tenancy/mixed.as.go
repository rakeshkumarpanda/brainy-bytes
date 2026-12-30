//== starter
type entry struct{ tenant, action, key string }

func mixed(log []entry) []string {
	// your code here. Return an empty slice and not nil if no key is dangerous
	return []string{"?"}
}
//== solution
import "sort"

type entry struct{ tenant, action, key string }

func mixed(log []entry) []string {
	last, bad := map[string]string{}, map[string]bool{}
	for _, e := range log {
		owner, known := last[e.key]
		if e.action == "set" {
			last[e.key] = e.tenant
		} else if known && owner != e.tenant {
			bad[e.key] = true
		}
	}
	keys := []string{}
	for key := range bad {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	return keys
}
//== tests
mixed([]entry{{"north", "set", "total"}, {"south", "get", "total"}})
mixed([]entry{{"north", "set", "n:total"}, {"south", "set", "s:total"}, {"north", "get", "n:total"}, {"south", "get", "s:total"}})
mixed([]entry{{"north", "set", "a"}, {"south", "set", "a"}, {"south", "get", "a"}})
mixed([]entry{{"north", "set", "b"}, {"south", "set", "b"}, {"north", "get", "b"}, {"south", "get", "c"}, {"x", "set", "a"}, {"y", "get", "a"}, {"y", "get", "a"}})
mixed([]entry{})
