//== starter
type cache struct{ askedAt, seconds int }

type service struct {
	exp   int
	push  int    // 0 means that there is no message
	cache *cache // nil means that the service remembers nothing
}

type window [2]any // seconds and name

func windows(services map[string]service, revokedAt int) []window {
	// your code here
	return []window{{-1, "?"}}
}
//== solution
import (
	"cmp"
	"slices"
)

type cache struct{ askedAt, seconds int }

type service struct {
	exp   int
	push  int    // 0 means that there is no message
	cache *cache // nil means that the service remembers nothing
}

type window [2]any // seconds and name

func windows(services map[string]service, revokedAt int) []window {
	left := map[string]int{}
	names := []string{}
	for name, s := range services {
		end := s.exp
		if s.push != 0 {
			end = min(end, s.push)
		}
		if s.cache != nil && s.cache.askedAt >= revokedAt {
			end = min(end, revokedAt)
		} else if s.cache != nil {
			end = min(end, s.cache.askedAt+s.cache.seconds)
		}
		left[name] = max(0, end-revokedAt)
		names = append(names, name)
	}
	slices.SortFunc(names, func(a, b string) int { return cmp.Or(cmp.Compare(left[b], left[a]), cmp.Compare(a, b)) })
	out := []window{}
	for _, name := range names {
		out = append(out, window{left[name], name})
	}
	return out
}
//== tests
windows(map[string]service{"orders": {exp: 600}, "mail": {exp: 600, push: 102}}, 100)
windows(map[string]service{"a": {exp: 600, cache: &cache{90, 30}}, "b": {exp: 110, cache: &cache{90, 30}}}, 100)
windows(map[string]service{"a": {exp: 600, cache: &cache{100, 30}}, "b": {exp: 50}}, 100)
windows(map[string]service{"a": {exp: 600, cache: &cache{20, 30}}}, 100)
windows(map[string]service{}, 5)
